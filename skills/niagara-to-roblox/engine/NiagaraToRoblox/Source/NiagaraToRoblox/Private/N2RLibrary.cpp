// niagara-to-roblox: takes a Niagara system apart so it can be rebuilt, layer by layer, in Roblox Studio.
//
// How it works. Every layer (one renderer of one emitter) gets two stand-ins beside it, on a copy of the system in memory:
//   paint  the same particles with the same material, but each particle's surface is unrolled flat, a tile for each, in front of a
//          camera of its own. Photographed over black and over white, that gives what every point of the surface looks like, and how
//          see-through it is, whatever the material does.
//   place  the same particles as tiny squares, one for each point of the mesh, coloured with where that point really is, the
//          material's own vertex movement included.
// The particle's number comes from the mesh renderer's own per-instance data, so one shot holds every particle of a layer.
// A sprite has no mesh: its picture is painted on a square with the sprite's own bindings, and its place is read from its attributes.
// It plays in a preview world stepped by hand, with everything made repeatable: two runs draw the same particles.
#include "N2RLibrary.h"

#include "AssetCompilingManager.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "FXSystem.h"
#include "HAL/FileManager.h"
#include "MaterialShared.h"
#include "Materials/Material.h"
#include "Materials/MaterialExpressionBreakMaterialAttributes.h"
#include "Materials/MaterialExpressionCameraPositionWS.h"
#include "Materials/MaterialExpressionCameraVectorWS.h"
#include "Materials/MaterialExpressionConstant.h"
#include "Materials/MaterialExpressionConstant3Vector.h"
#include "Materials/MaterialExpressionCustom.h"
#include "Materials/MaterialExpressionFresnel.h"
#include "Materials/MaterialExpressionMaterialFunctionCall.h"
#include "Materials/MaterialExpressionNamedReroute.h"
#include "Materials/MaterialExpressionParticleRandom.h"
#include "Materials/MaterialExpressionPixelNormalWS.h"
#include "Materials/MaterialExpressionTextureCoordinate.h"
#include "Materials/MaterialExpressionVertexInterpolator.h"
#include "Materials/MaterialExpressionWorldPosition.h"
#include "Materials/MaterialFunction.h"
#include "Materials/MaterialInstanceConstant.h"
#include "MeshUtilitiesCommon.h"
#include "Misc/Compression.h"
#include "Misc/FileHelper.h"
#include "Modules/ModuleManager.h"
#include "NiagaraComponent.h"
#include "NiagaraEmitter.h"
#include "NiagaraEmitterHandle.h"
#include "NiagaraLightRendererProperties.h"
#include "NiagaraMeshRendererProperties.h"
#include "NiagaraRibbonRendererProperties.h"
#include "NiagaraScriptSourceBase.h"
#include "NiagaraSimCache.h"
#include "NiagaraSpriteRendererProperties.h"
#include "NiagaraSystem.h"
#include "NiagaraSystemInstance.h"
#include "NiagaraSystemInstanceController.h"
#include "OverlappingCorners.h"
#include "PreviewScene.h"
#include "RenderingThread.h"
#include "SceneInterface.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "ShaderCompiler.h"
#include "StaticMeshAttributes.h"
#include "StaticMeshOperations.h"
#include "StaticMeshResources.h"
#include "TextureResource.h"
#include "UObject/GCObjectScopeGuard.h"
#include "UObject/Package.h"
#include "UObject/StrongObjectPtr.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, NiagaraToRoblox);

namespace N2R
{
	using FJson = TSharedRef<FJsonObject>;
	using FList = TArray<TSharedPtr<FJsonValue>>;

	// ---------------------------------------------------------------------------------------------------------------- small things

	TSharedPtr<FJsonObject> ReadJson(const FString& Path)
	{
		FString Text;
		TSharedPtr<FJsonObject> O;
		if (FFileHelper::LoadFileToString(Text, *Path))
		{
			TSharedRef<TJsonReader<>> R = TJsonReaderFactory<>::Create(Text);
			FJsonSerializer::Deserialize(R, O);
		}
		return O;
	}

	FString Text(const FJson& O)
	{
		FString Out;
		TSharedRef<TJsonWriter<>> W = TJsonWriterFactory<>::Create(&Out);
		FJsonSerializer::Serialize(O, W);
		return Out;
	}

	double Num(const TSharedPtr<FJsonObject>& O, const TCHAR* K, double Else)
	{
		double V = Else;
		O->TryGetNumberField(K, V);
		return V;
	}

	FVector Vec(const TSharedPtr<FJsonObject>& O, const TCHAR* K)
	{
		const FList* A;
		if (O->TryGetArrayField(K, A) && A->Num() >= 3) return FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber());
		return FVector::ZeroVector;
	}

	TSharedPtr<FJsonValue> N(double V) { return MakeShared<FJsonValueNumber>(V); }
	TSharedPtr<FJsonValue> S(const FString& V) { return MakeShared<FJsonValueString>(V); }
	FList Row(std::initializer_list<double> V) { FList L; for (double X : V) L.Add(N(X)); return L; }
	FList Row(const FVector& V) { return Row({ V.X, V.Y, V.Z }); }

	/** A name that can be a file's name. */
	FString Clean(const FString& In)
	{
		FString Out;
		for (TCHAR C : In) Out.AppendChar(FChar::IsAlnum(C) && C < 128 ? C : TEXT('_'));
		return Out;
	}

	/** Blocks of data in one file, each squeezed with zlib; the index of a block is its place and its sizes. */
	struct FBlocks
	{
		TUniquePtr<FArchive> File;
		FString Name;
		int64 At = 0;

		FBlocks(const FString& Folder, const FString& InName) : Name(InName) { File.Reset(IFileManager::Get().CreateFileWriter(*(Folder / Name))); }

		FList Add(const void* Data, int64 Bytes)
		{
			int32 Size = FCompression::CompressMemoryBound(NAME_Zlib, (int32)Bytes);
			TArray<uint8> Out;
			Out.SetNumUninitialized(Size);
			const bool bOk = Bytes > 0 && FCompression::CompressMemory(NAME_Zlib, Out.GetData(), Size, Data, (int32)Bytes, COMPRESS_BiasSpeed);
			if (!bOk) Size = 0;
			File->Serialize(Out.GetData(), Size);
			FList Where = Row({ (double)At, (double)Size, (double)Bytes });
			At += Size;
			return Where;
		}
	};

	// ------------------------------------------------------------------------------------------------------------------- materials

	template <class T> T* Node(UMaterial* M)
	{
		T* E = NewObject<T>(M);
		E->Material = M;
		E->MaterialExpressionGuid = FGuid::NewGuid();
		M->GetExpressionCollection().AddExpression(E);
		return E;
	}

	struct FPin { const TCHAR* Name; UMaterialExpression* From; int32 Output = 0; };

	UMaterialExpressionCustom* Code(UMaterial* M, const FString& Body, ECustomMaterialOutputType Type, std::initializer_list<FPin> Pins)
	{
		UMaterialExpressionCustom* C = Node<UMaterialExpressionCustom>(M);
		C->Code = Body;
		C->OutputType = Type;
		C->Inputs.Empty();
		for (const FPin& P : Pins)
		{
			if (!P.From) continue;
			FCustomInput I;
			I.InputName = P.Name;
			I.Input.Connect(P.Output, P.From);
			C->Inputs.Add(I);
		}
		C->RebuildOutputs();
		return C;
	}

	FString F3(const FVector& V) { return FString::Printf(TEXT("float3(%.7f,%.7f,%.7f)"), V.X, V.Y, V.Z); }

	/** The particle's number, inside a mesh particle's vertex code: the renderer keeps it in the instance's first custom number. */
	const TCHAR* NUMBER = TEXT("uint N=0;\n#if VF_USE_PRIMITIVE_SCENE_DATA\nN=asuint(LoadInstanceCustomDataFloat(Parameters.SceneData.InstanceData,0));\n#endif\n");

	/** Where a layer's stand-ins stand: the sheet's top left corner, and its directions. One unit is one pixel. */
	struct FSheet
	{
		FVector At, Right, Up;
		int32 Cols = 1, TileW = 1, TileH = 1;
	};

	using FSame = TMap<UMaterialExpression*, UMaterialExpression*>;

	/** A copy of everything that leads to E, so the vertex side can keep the nodes the pixel side changes. */
	UMaterialExpression* Apart(UMaterial* M, UMaterialExpression* E, FSame& Same)
	{
		if (!E) return nullptr;
		if (UMaterialExpression** Had = Same.Find(E)) return *Had;
		UMaterialExpression* C = DuplicateObject<UMaterialExpression>(E, M);
		C->Material = M;
		Same.Add(E, C);
		M->GetExpressionCollection().AddExpression(C);
		for (FExpressionInputIterator It{ C }; It; ++It)
		{
			if (It->Expression) It->Expression = Apart(M, It->Expression, Same);
		}
		if (UMaterialExpressionNamedRerouteUsage* U = Cast<UMaterialExpressionNamedRerouteUsage>(C))
		{
			U->Declaration = Cast<UMaterialExpressionNamedRerouteDeclaration>(Apart(M, U->Declaration, Same));
		}
		return C;
	}

	/** Everything that took its value from Old takes it from New (a node with one output; which part of it is read stays). */
	void Swap(UMaterial* M, UMaterialExpression* Old, UMaterialExpression* New, const TSet<UMaterialExpression*>& Leave)
	{
		for (UMaterialExpression* E : M->GetExpressions())
		{
			if (!E || E == New || Leave.Contains(E)) continue;
			for (FExpressionInputIterator It{ E }; It; ++It)
			{
				if (It->Expression == Old) { It->Expression = New; It->OutputIndex = 0; }
			}
		}
		for (int32 P = 0; P < MP_MAX; ++P)
		{
			FExpressionInput* I = M->GetExpressionInputForProperty((EMaterialProperty)P);
			if (I && I->Expression == Old) { I->Expression = New; I->OutputIndex = 0; }
		}
	}

	/** Wherever a material asks where the camera is, it hears where the review camera is. */
	void EyeStands(UMaterial* M, const FVector& Eye)
	{
		TArray<UMaterialExpression*> Was;
		for (UMaterialExpression* E : M->GetExpressions()) if (E && E->IsA<UMaterialExpressionCameraPositionWS>()) Was.Add(E);
		for (UMaterialExpression* E : Was)
		{
			UMaterialExpressionConstant3Vector* C = Node<UMaterialExpressionConstant3Vector>(M);
			C->Constant = FLinearColor(Eye);
			Swap(M, E, C, {});
		}
	}

	/** "Use Material Attributes" turned into plain pins, so the vertex offset can be reached. */
	void Unfold(UMaterial* M)
	{
		UMaterialEditorOnlyData* D = M->GetEditorOnlyData();
		UMaterialExpression* From = D->MaterialAttributes.Expression;
		const int32 Output = D->MaterialAttributes.OutputIndex;
		M->bUseMaterialAttributes = false;
		if (!From) return;
		UMaterialExpressionBreakMaterialAttributes* B = Node<UMaterialExpressionBreakMaterialAttributes>(M);
		B->MaterialAttributes.Connect(Output, From);
		const TPair<EMaterialProperty, const TCHAR*> Pins[] = {
			{ MP_BaseColor, TEXT("BaseColor") }, { MP_Metallic, TEXT("Metallic") }, { MP_Specular, TEXT("Specular") }, { MP_Roughness, TEXT("Roughness") },
			{ MP_EmissiveColor, TEXT("EmissiveColor") }, { MP_Opacity, TEXT("Opacity") }, { MP_OpacityMask, TEXT("OpacityMask") }, { MP_Normal, TEXT("Normal") },
			{ MP_WorldPositionOffset, TEXT("WorldPositionOffset") } };
		const TArray<FExpressionOutput>& Outs = B->GetOutputs();
		for (const auto& Pin : Pins)
		{
			for (int32 K = 0; K < Outs.Num(); ++K)
			{
				if (Outs[K].OutputName == FName(Pin.Value))
				{
					if (FExpressionInput* I = M->GetExpressionInputForProperty(Pin.Key)) I->Connect(K, B);
				}
			}
		}
	}

	/** The true place of a vertex (in the vertex code): where the particle puts it, and the material's own movement. */
	UMaterialExpression* TruePlace(UMaterial* M, FSame& Same, TSet<UMaterialExpression*>& Mine)
	{
		UMaterialExpressionWorldPosition* P = Node<UMaterialExpressionWorldPosition>(M);
		P->WorldPositionShaderOffset = WPT_ExcludeAllShaderOffsets;
		FExpressionInput& Offset = *M->GetExpressionInputForProperty(MP_WorldPositionOffset);
		UMaterialExpressionCustom* C;
		if (Offset.Expression)
		{
			FExpressionInput Was = Offset;
			C = Code(M, TEXT("return P+O;"), CMOT_Float3, { { TEXT("P"), P }, { TEXT("O"), Apart(M, Was.Expression, Same), Was.OutputIndex } });
			FExpressionInput& O = C->Inputs.Last().Input;
			O.Mask = Was.Mask; O.MaskR = Was.MaskR; O.MaskG = Was.MaskG; O.MaskB = Was.MaskB; O.MaskA = Was.MaskA;
		}
		else C = Code(M, TEXT("return P;"), CMOT_Float3, { { TEXT("P"), P } });
		Mine.Add(P);
		Mine.Add(C);
		return C;
	}

	UMaterialExpressionVertexInterpolator* Across(UMaterial* M, UMaterialExpression* From, TSet<UMaterialExpression*>& Mine)
	{
		UMaterialExpressionVertexInterpolator* V = Node<UMaterialExpressionVertexInterpolator>(M);
		V->Input.Connect(0, From);
		Mine.Add(V);
		return V;
	}

	/** Which views of the world a material asks for that a flat photograph can't answer. */
	void Trouble(const UMaterialInterface* Worn, bool bMesh, TSet<FString>& Out)
	{
		const UMaterial* M = Worn ? Worn->GetMaterial() : nullptr;
		if (!M) { Out.Add(TEXT("no material")); return; }
		if (M->MaterialDomain != MD_Surface) Out.Add(TEXT("not a surface material"));
		if (M->GetBlendMode() == BLEND_Modulate) Out.Add(TEXT("modulate blending: kept as grey darkening"));
		TArray<const UMaterialExpression*> All;
		for (const UMaterialExpression* E : M->GetExpressions()) if (E) All.Add(E);
		TArray<UMaterialFunctionInterface*> Functions;
		M->GetDependentFunctions(Functions);
		TSet<const UMaterialExpression*> Inside;
		for (UMaterialFunctionInterface* F : Functions)
		{
			if (!F) continue;
			for (const UMaterialExpression* E : F->GetExpressions()) if (E) { All.Add(E); Inside.Add(E); }
		}
		for (const UMaterialExpression* E : All)
		{
			const FString C = E->GetClass()->GetName();
			if (C == TEXT("MaterialExpressionSceneColor")) Out.Add(TEXT("reads the picture behind it (distortion)"));
			if (C == TEXT("MaterialExpressionSceneTexture") || C == TEXT("MaterialExpressionSceneDepth")) Out.Add(TEXT("reads the scene behind it"));
			if (C == TEXT("MaterialExpressionPixelDepth") || C == TEXT("MaterialExpressionScreenPosition")) Out.Add(TEXT("depends on the screen"));
			if (C == TEXT("MaterialExpressionTwoSidedSign") && bMesh && M->TwoSided) Out.Add(TEXT("paints its two sides differently: both get the front's paint"));
			if (C == TEXT("MaterialExpressionDepthFade")) Out.Add(TEXT("fades where it meets something solid: in Roblox it is cut there"));
			if (C == TEXT("MaterialExpressionWorldPosition") && Inside.Contains(E)) Out.Add(TEXT("world position inside a material function"));
			if (C == TEXT("MaterialExpressionCameraPositionWS") || C == TEXT("MaterialExpressionCameraVectorWS") || C == TEXT("MaterialExpressionFresnel"))
				Out.Add(TEXT("looks at where the camera is: kept as the review camera saw it, so from other sides it can differ"));
		}
	}

	/** The worn material again, with its base opened and changed by Edit. An instance keeps its own numbers and switches. */
	UMaterialInterface* Again(UMaterialInterface* Worn, TFunctionRef<void(UMaterial*)> Edit, bool bPlain)
	{
		TArray<UMaterialInstance*> Chain;
		UMaterialInterface* At = Worn;
		while (UMaterialInstance* I = Cast<UMaterialInstance>(At)) { Chain.Add(I); At = I->Parent; }
		UMaterial* Base = Cast<UMaterial>(At);
		if (!Base) return nullptr;
		UMaterial* M = DuplicateObject<UMaterial>(Base, GetTransientPackage(), MakeUniqueObjectName(GetTransientPackage(), UMaterial::StaticClass(), TEXT("N2R")));
		M->SetUsageByFlag(MATUSAGE_NiagaraMeshParticles, true);
		Edit(M);
		M->PostEditChange();
		UMaterialInterface* Parent = M;
		for (int32 K = Chain.Num() - 1; K >= 0; --K)
		{
			UMaterialInstanceConstant* C = Cast<UMaterialInstanceConstant>(Chain[K]);
			if (C) C = DuplicateObject<UMaterialInstanceConstant>(C, GetTransientPackage());
			else
			{
				C = NewObject<UMaterialInstanceConstant>(GetTransientPackage());
				C->CopyMaterialUniformParametersEditorOnly(Chain[K]);
			}
			C->SetParentEditorOnly(Parent, false);
			if (bPlain) C->BasePropertyOverrides = FMaterialInstanceBasePropertyOverrides();
			C->PostEditChange();
			Parent = C;
		}
		return Parent;
	}

	/** Paint: the same look, with every particle's surface laid out flat on the sheet. Cells: a sprite's picture sheet (columns, rows). */
	UMaterialInterface* PaintCopy(UMaterialInterface* Worn, const FSheet& Sheet, const FVector& Eye, const FVector2D& Cells)
	{
		return Again(Worn, [&](UMaterial* M)
		{
			if (M->bUseMaterialAttributes) Unfold(M);
			const bool bBoth = M->TwoSided;
			M->TwoSided = true;
			EyeStands(M, Eye);
			FSame Same;
			TSet<UMaterialExpression*> Mine;
			UMaterialExpression* Place = TruePlace(M, Same, Mine);
			// what the vertex side uses is a copy by now; the pixel side's own nodes are the ones that change
			for (int32 P = MP_CustomizedUVs0; P <= MP_CustomizedUVs7; ++P)
			{
				FExpressionInput* I = M->GetExpressionInputForProperty((EMaterialProperty)P);
				if (I && I->Expression) I->Expression = Apart(M, I->Expression, Same);
			}
			TSet<UMaterialExpression*> Leave = Mine;
			for (const auto& Pair : Same) Leave.Add(Pair.Value);
			UMaterialExpression* True = nullptr;
			auto TruePixel = [&]() { if (!True) { True = Across(M, Place, Mine); Leave.Add(True); } return True; };
			UMaterialExpression* Look = nullptr; // from the surface to the eye, as it really stands
			auto TrueLook = [&]()
			{
				if (!Look) { Look = Code(M, FString::Printf(TEXT("return normalize(%s-P);"), *F3(Eye)), CMOT_Float3, { { TEXT("P"), TruePixel() } }); Leave.Add(Look); }
				return Look;
			};
			TArray<UMaterialExpression*> Was;
			for (UMaterialExpression* E : M->GetExpressions()) if (E && !Leave.Contains(E)) Was.Add(E);
			for (UMaterialExpression* E : Was)
			{
				if (E->IsA<UMaterialExpressionWorldPosition>()) Swap(M, E, TruePixel(), Leave);
				else if (E->IsA<UMaterialExpressionCameraVectorWS>()) Swap(M, E, TrueLook(), Leave);
				else if (UMaterialExpressionFresnel* F = Cast<UMaterialExpressionFresnel>(E))
				{
					UMaterialExpression* Normal = F->Normal.Expression;
					int32 Output = F->Normal.OutputIndex;
					if (!Normal) { Normal = Node<UMaterialExpressionPixelNormalWS>(M); Output = 0; Leave.Add(Normal); }
					const FString Facing = bBoth ? TEXT("abs(dot(A*Parameters.TwoSidedSign,V))") : TEXT("max(0,dot(A*Parameters.TwoSidedSign,V))");
					FString Body = TEXT("float D=") + Facing + TEXT(";float B=");
					Body += F->BaseReflectFractionIn.Expression ? FString(TEXT("BI")) : FString::Printf(TEXT("%f"), F->BaseReflectFraction);
					Body += TEXT(";return pow(max(abs(1-D),.0001),");
					Body += F->ExponentIn.Expression ? FString(TEXT("EI")) : FString::Printf(TEXT("%f"), F->Exponent);
					Body += TEXT(")*(1-B)+B;");
					UMaterialExpression* C = Code(M, Body, CMOT_Float1, { { TEXT("A"), Normal, Output }, { TEXT("V"), TrueLook() },
						{ TEXT("EI"), F->ExponentIn.Expression, F->ExponentIn.OutputIndex }, { TEXT("BI"), F->BaseReflectFractionIn.Expression, F->BaseReflectFractionIn.OutputIndex } });
					Swap(M, F, C, Leave);
				}
			}
			UMaterialEditorOnlyData* D = M->GetEditorOnlyData();
			if (Cells.X > 1.01 || Cells.Y > 1.01)
			{
				// a sprite shows one cell of its sheet; its number is brought in through the material's "particle random"
				for (int32 K = 0; K < 2; ++K)
				{
					UMaterialExpressionTextureCoordinate* Raw = Node<UMaterialExpressionTextureCoordinate>(M);
					UMaterialExpressionParticleRandom* Which = Node<UMaterialExpressionParticleRandom>(M);
					D->CustomizedUVs[K].Connect(0, Code(M, FString::Printf(TEXT("float I=floor(R+.0001)+%d,C=%f,W=%f;return (float2(fmod(I,C),floor(I/C))+UV)/float2(C,W);"), K, Cells.X, Cells.Y),
						CMOT_Float2, { { TEXT("R"), Which }, { TEXT("UV"), Raw } }));
				}
				M->NumCustomizedUVs = FMath::Max(M->NumCustomizedUVs, 2);
			}
			UMaterialExpressionTextureCoordinate* Flat = Node<UMaterialExpressionTextureCoordinate>(M);
			Flat->CoordinateIndex = 7;
			UMaterialExpressionWorldPosition* Here = Node<UMaterialExpressionWorldPosition>(M);
			Here->WorldPositionShaderOffset = WPT_ExcludeAllShaderOffsets;
			const FString Body = FString(NUMBER) + FString::Printf(TEXT("float2 p=(float2(N%%%d,N/%d)+K)*float2(%d,%d);\nreturn %s+%s*p.x-%s*p.y-P;"),
				Sheet.Cols, Sheet.Cols, Sheet.TileW, Sheet.TileH, *F3(Sheet.At), *F3(Sheet.Right), *F3(Sheet.Up));
			M->GetExpressionInputForProperty(MP_WorldPositionOffset)->Connect(0, Code(M, Body, CMOT_Float3, { { TEXT("P"), Here }, { TEXT("K"), Flat } }));
		}, false);
	}

	/** Place: every point of the mesh as a small square coloured with where it really is: its left half whole sixteenths of a metre
	 *  (plus 1024, so nothing is negative), its right half what is left over. A half float alone would be too coarse. */
	UMaterialInterface* PlaceCopy(UMaterialInterface* Worn, const FSheet& Sheet, const FVector& Eye)
	{
		return Again(Worn, [&](UMaterial* M)
		{
			if (M->bUseMaterialAttributes) Unfold(M);
			EyeStands(M, Eye);
			FSame Same;
			TSet<UMaterialExpression*> Mine;
			UMaterialExpression* Place = TruePlace(M, Same, Mine);
			for (int32 P = 0; P < MP_MAX; ++P)
			{
				FExpressionInput* I = M->GetExpressionInputForProperty((EMaterialProperty)P);
				if (I) I->Expression = nullptr;
			}
			M->NumCustomizedUVs = 0;
			M->BlendMode = BLEND_Opaque;
			M->SetShadingModel(MSM_Unlit);
			M->TwoSided = true;
			M->bDisableDepthTest = false;
			UMaterialExpressionTextureCoordinate* Corner = Node<UMaterialExpressionTextureCoordinate>(M);
			Corner->CoordinateIndex = 7;
			UMaterialExpressionTextureCoordinate* Cell = Node<UMaterialExpressionTextureCoordinate>(M);
			Cell->CoordinateIndex = 6;
			UMaterialExpressionWorldPosition* Here = Node<UMaterialExpressionWorldPosition>(M);
			Here->WorldPositionShaderOffset = WPT_ExcludeAllShaderOffsets;
			const FString Body = FString(NUMBER) + FString::Printf(TEXT("float2 p=float2(N%%%d,N/%d)*float2(%d,%d)+(G+K)*float2(4,2);\nreturn %s+%s*p.x-%s*p.y-P;"),
				Sheet.Cols, Sheet.Cols, Sheet.TileW, Sheet.TileH, *F3(Sheet.At), *F3(Sheet.Right), *F3(Sheet.Up));
			M->GetExpressionInputForProperty(MP_WorldPositionOffset)->Connect(0, Code(M, Body, CMOT_Float3, { { TEXT("P"), Here }, { TEXT("G"), Cell }, { TEXT("K"), Corner } }));
			UMaterialExpression* Both = Code(M, TEXT("return float4(P,K.x);"), CMOT_Float4, { { TEXT("P"), Place }, { TEXT("K"), Corner } });
			UMaterialExpression* Seen = Code(M, TEXT("float3 w=floor(A.xyz/6.25);return A.w<.5?w+1024:A.xyz-w*6.25;"), CMOT_Float3, { { TEXT("A"), Across(M, Both, Mine) } });
			M->GetExpressionInputForProperty(MP_EmissiveColor)->Connect(0, Seen);
		}, true);
	}

	/** One plain light, for the far backdrop. */
	UMaterial* Plain(float Light)
	{
		UMaterial* M = NewObject<UMaterial>(GetTransientPackage());
		M->SetShadingModel(MSM_Unlit);
		M->TwoSided = true;
		UMaterialExpressionConstant* C = Node<UMaterialExpressionConstant>(M);
		C->R = Light;
		M->GetEditorOnlyData()->EmissiveColor.Connect(0, C);
		M->PostEditChange();
		return M;
	}

	// ---------------------------------------------------------------------------------------------------------------------- meshes

	/** A mesh made straight from its points, kept exactly as given. */
	UStaticMesh* Build(const TArray<FStaticMeshBuildVertex>& Points, const TArray<uint32>& Index, const TArray<FIntVector>& Parts, int32 Slots)
	{
		UStaticMesh* M = NewObject<UStaticMesh>(GetTransientPackage());
		M->NeverStream = true;
		TArray<FStaticMaterial> Worn;
		for (int32 K = 0; K < FMath::Max(1, Slots); ++K) Worn.Add(FStaticMaterial(UMaterial::GetDefaultMaterial(MD_Surface), *FString::Printf(TEXT("S%d"), K), *FString::Printf(TEXT("S%d"), K)));
		M->SetStaticMaterials(Worn);
		TUniquePtr<FStaticMeshRenderData> Data = MakeUnique<FStaticMeshRenderData>();
		Data->AllocateLODResources(1);
		FStaticMeshLODResources& L = Data->LODResources[0];
		L.VertexBuffers.StaticMeshVertexBuffer.SetUseFullPrecisionUVs(true);
		L.VertexBuffers.StaticMeshVertexBuffer.SetUseHighPrecisionTangentBasis(true);
		L.VertexBuffers.PositionVertexBuffer.Init(Points, true);
		L.VertexBuffers.StaticMeshVertexBuffer.Init(Points, MAX_STATIC_TEXCOORDS, true);
		L.VertexBuffers.ColorVertexBuffer.Init(Points, true);
		L.bHasColorVertexData = true;
		L.IndexBuffer.SetIndices(Index, EIndexBufferStride::Force32Bit);
		L.BuffersSize = (uint32)(Points.Num() * sizeof(FStaticMeshBuildVertex) + Index.Num() * 4); // (a mesh that says 0 here is never drawn)
		for (const FIntVector& P : Parts) // (slot, first triangle, triangles)
		{
			FStaticMeshSection& Sec = L.Sections.AddDefaulted_GetRef();
			Sec.MaterialIndex = P.X;
			Sec.FirstIndex = P.Y * 3;
			Sec.NumTriangles = P.Z;
			Sec.MinVertexIndex = 0;
			Sec.MaxVertexIndex = Points.Num() - 1;
			Sec.bCastShadow = false;
			Sec.bEnableCollision = false;
		}
		// (its points are drawn far from where they say they are: its bounds hold everything, so it is never culled)
		const FVector Far(3.9e6);
		Data->Bounds = FBoxSphereBounds(FBox(-Far, Far));
		Data->ScreenSize[0].Default = 1.f;
		M->SetRenderData(MoveTemp(Data));
		M->SetPositiveBoundsExtension(FVector::ZeroVector);
		M->InitResources();
		M->CalculateExtendedBounds();
		return M;
	}

	struct FShape
	{
		TArray<FStaticMeshBuildVertex> Points; // as the engine draws them
		TArray<uint32> Index;
		TArray<FIntVector> Parts;
		int32 Slots = 1;
		TArray<FVector2f> Flat; // each triangle corner's place on the tile, 0 to 1
		float Aspect = 1; // the tile's width over its height
		FString Layout;
	};

	FShape Square(const FVector& Right, const FVector& Up)
	{
		FShape A;
		const FVector3f R(Right), U(Up), F(FVector3f(Right ^ Up) * -1.f);
		for (int32 K = 0; K < 4; ++K)
		{
			FStaticMeshBuildVertex V;
			FMemory::Memzero(V);
			const FVector2f UV((float)(K % 2), (float)(K / 2));
			V.Position = R * (UV.X - .5f) - U * (UV.Y - .5f);
			V.TangentX = R;
			V.TangentY = -U;
			V.TangentZ = FVector3f::CrossProduct(R, -U).GetSafeNormal();
			if (FVector3f::DotProduct(V.TangentZ, F) < 0) V.TangentZ = -V.TangentZ;
			for (FVector2f& W : V.UVs) W = UV;
			V.Color = FColor::White;
			A.Points.Add(V);
		}
		A.Index = { 0, 1, 2, 2, 1, 3 };
		for (uint32 I : A.Index) A.Flat.Add(A.Points[I].UVs[0]);
		A.Parts.Add(FIntVector(0, 0, 2));
		A.Layout = TEXT("square");
		return A;
	}

	/** Reads a mesh as it is drawn, and lays its surface out flat: by its own picture coordinates when nothing overlaps in them, else
	 *  by a fresh layout of the engine's. */
	bool ReadShape(UStaticMesh* Mesh, FShape& A)
	{
		const FStaticMeshRenderData* Data = Mesh ? Mesh->GetRenderData() : nullptr;
		if (!Data || Data->LODResources.Num() == 0) return false;
		const FStaticMeshLODResources& L = Data->LODResources[0];
		const FPositionVertexBuffer& P = L.VertexBuffers.PositionVertexBuffer;
		const FStaticMeshVertexBuffer& T = L.VertexBuffers.StaticMeshVertexBuffer;
		const FColorVertexBuffer& C = L.VertexBuffers.ColorVertexBuffer;
		if (P.GetNumVertices() == 0 || T.GetNumTexCoords() == 0 || !P.GetVertexData() || !T.GetTangentData()) return false;
		for (uint32 K = 0; K < P.GetNumVertices(); ++K)
		{
			FStaticMeshBuildVertex V;
			FMemory::Memzero(V);
			V.Position = P.VertexPosition(K);
			V.TangentX = FVector3f(T.VertexTangentX(K));
			V.TangentY = FVector3f(T.VertexTangentY(K));
			V.TangentZ = FVector3f(T.VertexTangentZ(K));
			for (uint32 U = 0; U < MAX_STATIC_TEXCOORDS; ++U) V.UVs[U] = T.GetVertexUV(K, FMath::Min(U, T.GetNumTexCoords() - 1));
			V.Color = C.GetNumVertices() == P.GetNumVertices() ? C.VertexColor(K) : FColor::White;
			A.Points.Add(V);
		}
		TArray<uint32> All;
		L.IndexBuffer.GetCopy(All);
		for (const FStaticMeshSection& Sec : L.Sections)
		{
			A.Parts.Add(FIntVector(Sec.MaterialIndex, A.Index.Num() / 3, Sec.NumTriangles));
			for (uint32 K = 0; K < Sec.NumTriangles * 3; ++K) A.Index.Add(All[Sec.FirstIndex + K]);
			A.Slots = FMath::Max(A.Slots, Sec.MaterialIndex + 1);
		}
		const int32 Tris = A.Index.Num() / 3;
		if (Tris == 0) return false;
		auto Corner = [&](int32 K) -> const FStaticMeshBuildVertex& { return A.Points[A.Index[K]]; };
		// its own coordinates, fitted to the tile: do any two triangles share a place?
		FVector2f Lo(MAX_flt), Hi(-MAX_flt);
		for (int32 K = 0; K < Tris * 3; ++K) { Lo = FVector2f::Min(Lo, Corner(K).UVs[0]); Hi = FVector2f::Max(Hi, Corner(K).UVs[0]); }
		const FVector2f Span = FVector2f::Max(Hi - Lo, FVector2f(1e-5f));
		constexpr int32 Side = 512;
		TArray<uint8> Hits;
		Hits.SetNumZeroed(Side * Side);
		double Flatless = 0, Area = 0, Turned = 0, Laid = 0, StretchU = 0, StretchV = 0;
		for (int32 K = 0; K < Tris; ++K)
		{
			FVector2f Q[3];
			for (int32 J = 0; J < 3; ++J) Q[J] = (Corner(K * 3 + J).UVs[0] - Lo) / Span * (float)Side;
			const FVector3f E1 = Corner(K * 3 + 1).Position - Corner(K * 3).Position, E2 = Corner(K * 3 + 2).Position - Corner(K * 3).Position;
			const double Big = FVector3f::CrossProduct(E1, E2).Size() * .5;
			const FVector2f A1 = Q[1] - Q[0], A2 = Q[2] - Q[0];
			const double D = (double)A1.X * A2.Y - (double)A1.Y * A2.X;
			Area += Big;
			if (FMath::Abs(D) < 1e-4) { Flatless += Big; continue; }
			(D < 0 ? Turned : Laid) += Big;
			// how long a step across the tile is on the surface, sideways and down
			const FVector3f dU = (E1 * A2.Y - E2 * A1.Y) / (float)D, dV = (E2 * A1.X - E1 * A2.X) / (float)D;
			StretchU += dU.Size() * Big;
			StretchV += dV.Size() * Big;
			const int32 X0 = FMath::Clamp(FMath::FloorToInt32(FMath::Min3(Q[0].X, Q[1].X, Q[2].X)), 0, Side - 1), X1 = FMath::Clamp(FMath::CeilToInt32(FMath::Max3(Q[0].X, Q[1].X, Q[2].X)), 0, Side - 1);
			const int32 Y0 = FMath::Clamp(FMath::FloorToInt32(FMath::Min3(Q[0].Y, Q[1].Y, Q[2].Y)), 0, Side - 1), Y1 = FMath::Clamp(FMath::CeilToInt32(FMath::Max3(Q[0].Y, Q[1].Y, Q[2].Y)), 0, Side - 1);
			for (int32 Y = Y0; Y <= Y1; ++Y) for (int32 X = X0; X <= X1; ++X)
			{
				const FVector2f W = FVector2f(X + .5f, Y + .5f) - Q[0];
				const double S1 = ((double)W.X * A2.Y - (double)W.Y * A2.X) / D, S2 = ((double)A1.X * W.Y - (double)A1.Y * W.X) / D;
				if (S1 > .002 && S2 > .002 && S1 + S2 < .998) { uint8& H = Hits[Y * Side + X]; if (H < 255) ++H; }
			}
		}
		int64 Once = 0, More = 0;
		for (uint8 H : Hits) { Once += H > 0; More += H > 1; }
		if (Once > 0 && More <= Once * .02 && Flatless <= Area * .05)
		{
			const bool bMirror = Turned > Laid; // (laid out as it is seen from its front, so the front stays the front)
			for (int32 K = 0; K < Tris * 3; ++K)
			{
				FVector2f Q = (Corner(K).UVs[0] - Lo) / Span;
				if (bMirror) Q.X = 1 - Q.X;
				A.Flat.Add(Q);
			}
			A.Aspect = (float)FMath::Clamp(StretchU / FMath::Max(StretchV, 1e-9), .25, 4.);
			A.Layout = bMirror ? TEXT("its own, mirrored") : TEXT("its own");
			return true;
		}
		// a fresh layout
		FMeshDescription D;
		FStaticMeshAttributes Att(D);
		Att.Register();
		Att.GetVertexInstanceUVs().SetNumChannels(2);
		TMap<FVector3f, FVertexID> At;
		const FPolygonGroupID Group = D.CreatePolygonGroup();
		Att.GetPolygonGroupMaterialSlotNames()[Group] = TEXT("S0");
		TArray<FVertexInstanceID> Ids;
		for (int32 K = 0; K < Tris; ++K)
		{
			FVertexID V[3];
			for (int32 J = 0; J < 3; ++J)
			{
				const FVector3f& Q = Corner(K * 3 + J).Position;
				FVertexID* Had = At.Find(Q);
				if (!Had) { FVertexID New = D.CreateVertex(); Att.GetVertexPositions()[New] = Q; Had = &At.Add(Q, New); }
				V[J] = *Had;
			}
			FVertexInstanceID I[3];
			for (int32 J = 0; J < 3; ++J)
			{
				I[J] = D.CreateVertexInstance(V[J]);
				Att.GetVertexInstanceNormals()[I[J]] = Corner(K * 3 + J).TangentZ;
				Att.GetVertexInstanceTangents()[I[J]] = Corner(K * 3 + J).TangentX;
				Att.GetVertexInstanceUVs().Set(I[J], 0, Corner(K * 3 + J).UVs[0]);
				Ids.Add(I[J]);
			}
			if (V[0] != V[1] && V[1] != V[2] && V[0] != V[2]) D.CreateTriangle(Group, { I[0], I[1], I[2] });
		}
		FOverlappingCorners Near;
		FStaticMeshOperations::FindOverlappingCorners(Near, D, 1e-5f);
		if (!FStaticMeshOperations::CreateLightMapUVLayout(D, 0, 1, 256, ELightmapUVVersion::Latest, Near)) return false;
		for (const FVertexInstanceID& I : Ids) A.Flat.Add(D.IsVertexInstanceValid(I) ? Att.GetVertexInstanceUVs().Get(I, 1) : FVector2f::ZeroVector);
		A.Layout = TEXT("fresh");
		return true;
	}

	/** The mesh to paint: the same corners, each triangle on its own, its flat place in the last set of coordinates. Every triangle turns its
	 *  front to the sheet's camera, however it lies there: a material can look different from behind, and its normals turn round with it. */
	UStaticMesh* PaintMesh(const FShape& A)
	{
		TArray<FStaticMeshBuildVertex> V;
		TArray<uint32> I;
		for (int32 K = 0; K < A.Index.Num(); ++K)
		{
			FStaticMeshBuildVertex P = A.Points[A.Index[K]];
			P.UVs[7] = A.Flat[K];
			V.Add(P);
		}
		for (int32 K = 0; K + 2 < A.Index.Num(); K += 3)
		{
			const FVector2f E1 = A.Flat[K + 1] - A.Flat[K], E2 = A.Flat[K + 2] - A.Flat[K];
			const bool bBehind = E1.X * E2.Y - E1.Y * E2.X > 0; // (clockwise on the sheet is seen from behind)
			I.Append({ (uint32)K, (uint32)(bBehind ? K + 2 : K + 1), (uint32)(bBehind ? K + 1 : K + 2) });
		}
		return Build(V, I, A.Parts, A.Slots);
	}

	/** The mesh that tells its places: for every point a small square whose four corners all carry that point. Each slot's material moves
	 *  points its own way, so a point stands in the part that draws it. */
	UStaticMesh* PlaceMesh(const FShape& A, int32 Wide)
	{
		TArray<int32> Part;
		Part.Init(0, A.Points.Num());
		for (int32 S = 0; S < A.Parts.Num(); ++S) for (int32 K = A.Parts[S].Y * 3; K < (A.Parts[S].Y + A.Parts[S].Z) * 3; ++K) Part[A.Index[K]] = S;
		TArray<FStaticMeshBuildVertex> V;
		TArray<uint32> I;
		TArray<FIntVector> Parts;
		for (int32 S = 0; S < A.Parts.Num(); ++S)
		{
			const int32 First = I.Num() / 3;
			for (int32 K = 0; K < A.Points.Num(); ++K)
			{
				if (Part[K] != S) continue;
				const uint32 B = V.Num();
				for (int32 J = 0; J < 4; ++J)
				{
					FStaticMeshBuildVertex P = A.Points[K];
					P.UVs[6] = FVector2f((float)(K % Wide), (float)(K / Wide));
					P.UVs[7] = FVector2f((float)(J % 2), (float)(J / 2));
					V.Add(P);
				}
				I.Append({ B, B + 1, B + 2, B + 2, B + 1, B + 3 });
			}
			if (I.Num() / 3 > First) Parts.Add(FIntVector(A.Parts[S].X, First, I.Num() / 3 - First));
		}
		return Build(V, I, Parts, A.Slots);
	}

	// ------------------------------------------------------------------------------------------------------------------ the system

	FString Enum(const TCHAR* Type, int64 V)
	{
		const UEnum* E = FindFirstObject<UEnum>(Type, EFindFirstObjectOptions::None);
		return E ? E->GetNameStringByValue(V) : FString::FromInt((int32)V);
	}

	/** A copy of the system that plays the same way every time: fixed seeds, its particles worked out on the processor, where they can
	 *  be read, and every attribute kept. */
	UNiagaraSystem* Repeatable(UNiagaraSystem* System, int32 Seed, TArray<FString>& Notes)
	{
		UNiagaraSystem* Sys = DuplicateObject<UNiagaraSystem>(System, GetTransientPackage(), MakeUniqueObjectName(GetTransientPackage(), UNiagaraSystem::StaticClass(), TEXT("N2RSystem")));
		auto Flag = [&](const TCHAR* Name, bool bOn)
		{
			if (FBoolProperty* P = FindFProperty<FBoolProperty>(UNiagaraSystem::StaticClass(), Name)) P->SetPropertyValue_InContainer(Sys, bOn);
		};
		Flag(TEXT("bDeterminism"), true);
		Flag(TEXT("bTrimAttributes"), false);
		Flag(TEXT("bTrimAttributesOnCook"), false);
		Flag(TEXT("bCompressAttributes"), false);
		if (FIntProperty* P = FindFProperty<FIntProperty>(UNiagaraSystem::StaticClass(), TEXT("RandomSeed"))) P->SetPropertyValue_InContainer(Sys, Seed);
		int32 Count = 0;
		for (FNiagaraEmitterHandle& H : Sys->GetEmitterHandles())
		{
			FVersionedNiagaraEmitterData* D = H.GetEmitterData();
			if (!D) continue;
			++Count;
			if (!D->bDeterminism) { D->bDeterminism = true; D->RandomSeed = Seed + 7919 * Count; }
			if (D->SimTarget == ENiagaraSimTarget::GPUComputeSim)
			{
				D->SimTarget = ENiagaraSimTarget::CPUSim;
				Notes.Add(H.GetName().ToString() + TEXT(": its GPU particles were worked out on the processor, for the film and the bake alike"));
			}
#if WITH_EDITORONLY_DATA
			if (D->GraphSource) D->GraphSource->MarkNotSynchronized(TEXT("N2R"));
#endif
		}
		return Sys;
	}

	/** Layers that stay out ("without": a stage's own floor and backdrop, a trick with the screen): nothing draws them, but they still run, so
	 *  whatever else listens to their particles goes on as before. Names are an emitter's, or a layer's (the emitter's and _0, _1 ...). */
	void Without(UNiagaraSystem* Sys, const TSharedPtr<FJsonObject>& Set)
	{
		const FList* Names = nullptr;
		if (!Set->TryGetArrayField(TEXT("without"), Names)) return;
		for (FNiagaraEmitterHandle& H : Sys->GetEmitterHandles())
		{
			FVersionedNiagaraEmitterData* D = H.GetEmitterData();
			if (!D) continue;
			int32 Place = -1;
			for (UNiagaraRendererProperties* R : D->GetRenderers())
			{
				++Place;
				const FString Plain = Clean(H.GetName().ToString());
				for (const TSharedPtr<FJsonValue>& V : *Names)
				{
					const FString Want = V->AsString();
					if (Want == H.GetName().ToString() || Want == Plain || Want == FString::Printf(TEXT("%s_%d"), *Plain, Place)) R->SetIsEnabled(false);
				}
			}
		}
	}

	// ------------------------------------------------------------------------------------------------------------------- the studio

	class FStage
	{
	public:
		FPreviewScene Scene;
		UWorld* World = nullptr;
		UNiagaraComponent* NC = nullptr;
		USceneCaptureComponent2D* Cap = nullptr;
		UStaticMeshComponent* Back = nullptr;
		TStrongObjectPtr<UMaterial> Black, White;
		float Dt = 1.f / 60.f;
		int32 Sub = 1, Skip = 0;
		double Clock = 0;

		FStage(UNiagaraSystem* Sys, const TSharedPtr<FJsonObject>& Set)
			: Scene(FPreviewScene::ConstructionValues().SetCreatePhysicsScene(false).ShouldSimulatePhysics(false).SetTransactional(false)
				.SetLightBrightness((float)Num(Set, TEXT("sun"), UE_PI)).SetSkyBrightness((float)Num(Set, TEXT("sky"), 1.)))
		{
			World = Scene.GetWorld();
			if (!World->FXSystem.IsValid() && World->Scene)
			{
				World->FXSystem = FFXSystemInterface::Create(World->GetFeatureLevel(), World->Scene);
				World->Scene->SetFXSystem(World->FXSystem.Get());
			}
			Sub = FMath::Max(1, (int32)Num(Set, TEXT("sub"), 1));
			Dt = (float)(1. / (Num(Set, TEXT("fps"), 60) * Sub));
			Skip = (int32)Num(Set, TEXT("skip"), 0);
			Clock = World->TimeSeconds;

			Black.Reset(Plain(0));
			White.Reset(Plain(1));
			Back = NewObject<UStaticMeshComponent>(GetTransientPackage());
			Back->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")));
			Back->SetMaterial(0, Black.Get());
			Back->CastShadow = false;
			Scene.AddComponent(Back, FTransform(FRotator::ZeroRotator, FVector::ZeroVector, FVector(6000)));

			NC = NewObject<UNiagaraComponent>(GetTransientPackage());
			NC->SetAutoActivate(false);
			NC->SetAsset(Sys);
			NC->SetForceSolo(true); // (it ticks itself: a preview world's tick never reaches it)
			NC->SetAllowScalability(false);
			NC->SetRandomSeedOffset((int32)Num(Set, TEXT("seed"), 0));
			NC->SetSystemFixedBounds(FBox(FVector(-3.9e6), FVector(3.9e6)));
			Scene.AddComponent(NC, FTransform(Vec(Set, TEXT("offset"))));
			NC->Activate(true);

			Cap = NewObject<USceneCaptureComponent2D>(GetTransientPackage());
			Cap->bCaptureEveryFrame = false;
			Cap->bCaptureOnMovement = false;
			Cap->CaptureSource = ESceneCaptureSource::SCS_SceneColorHDR;
			Cap->ShowFlags.SetTemporalAA(false);
			Cap->ShowFlags.SetAntiAliasing(false);
			Cap->ShowFlags.SetMotionBlur(false);
			Cap->ShowFlags.SetEyeAdaptation(false);
			Cap->ShowFlags.SetBloom(false);
			Cap->ShowFlags.SetFog(false);
			Cap->ShowFlags.SetAtmosphere(false);
			Cap->ShowFlags.SetSeparateTranslucency(false); // (everything see-through goes into the one picture that is read)
			Cap->PostProcessBlendWeight = 1.f;
			FPostProcessSettings& PP = Cap->PostProcessSettings;
			PP.bOverride_AutoExposureMethod = true;
			PP.AutoExposureMethod = EAutoExposureMethod::AEM_Manual;
			PP.bOverride_AutoExposureBias = true;
			PP.AutoExposureBias = 0.f;
			PP.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
			PP.AutoExposureApplyPhysicalCameraExposure = 0;
			Scene.AddComponent(Cap, FTransform::Identity);
		}

		static void Settle()
		{
			FAssetCompilingManager::Get().FinishAllCompilation();
			if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
			FlushRenderingCommands();
		}

		static UTextureRenderTarget2D* Target(int32 W, int32 H)
		{
			UTextureRenderTarget2D* RT = NewObject<UTextureRenderTarget2D>(GetTransientPackage());
			RT->RenderTargetFormat = RTF_RGBA16f;
			RT->ClearColor = FLinearColor::Black;
			RT->InitAutoFormat(W, H);
			RT->UpdateResourceImmediate(true);
			return RT;
		}

		void Restart()
		{
			World->TimeSeconds = World->UnpausedTimeSeconds = World->RealTimeSeconds = Clock;
			NC->ReinitializeSystem(); // (a plain reset starts it over but leaves the particles it already had)
			for (int32 K = 0; K < Skip; ++K) Tick();
			if (Skip == 0) NC->AdvanceSimulation(1, 1e-6f); // (what is born at once is there in the first picture)
			Refresh();
		}

		void Tick()
		{
			World->TimeSeconds += Dt;
			World->UnpausedTimeSeconds += Dt;
			World->RealTimeSeconds += Dt;
			World->DeltaTimeSeconds = Dt;
			NC->AdvanceSimulation(1, Dt);
			if (World->FXSystem.IsValid()) World->FXSystem->Tick(World, Dt);
		}

		void Refresh()
		{
			NC->MarkRenderStateDirty();
			World->SendAllEndOfFrameUpdates();
		}

		void Step()
		{
			for (int32 K = 0; K < Sub; ++K) Tick();
			Refresh();
		}

		void Aim(const FVector& Pos, const FVector& Target, float Fov)
		{
			Cap->ProjectionType = ECameraProjectionMode::Perspective;
			Cap->FOVAngle = Fov;
			Cap->SetWorldLocationAndRotation(Pos, (Target - Pos).Rotation());
		}

		/** Flat on to a sheet, one unit to a pixel: from so far away, through so narrow a lens, that every ray is all but parallel. */
		void AimFlat(const FSheet& Sheet, int32 W, int32 H, int32 Down)
		{
			const double Away = 60000.;
			const FVector Look = Sheet.Right ^ Sheet.Up;
			const FVector Mid = Sheet.At + Sheet.Right * (W * .5) - Sheet.Up * (H * .5 + Down);
			Cap->ProjectionType = ECameraProjectionMode::Perspective;
			Cap->FOVAngle = (float)FMath::RadiansToDegrees(2. * FMath::Atan(W * .5 / Away));
			Cap->SetWorldLocationAndRotation(Mid - Look * Away, FRotationMatrix::MakeFromXZ(Look, Sheet.Up).ToQuat());
		}

		void Shoot(UTextureRenderTarget2D* RT, bool bWhite, TArray<FFloat16Color>& Out)
		{
			Back->SetMaterial(0, bWhite ? White.Get() : Black.Get());
			World->SendAllEndOfFrameUpdates();
			Cap->TextureTarget = RT;
			Cap->CaptureScene();
			FlushRenderingCommands();
			RT->GameThread_GetRenderTargetResource()->ReadFloat16Pixels(Out);
		}

		/** Shaders are asked for when something is first drawn, and until they are there it draws as a grey stand-in: so the whole take
		 *  is played beforehand, drawn at the moments that matter, and waited on; then once more. */
		void Warm(int32 Frames, TFunctionRef<void(int32)> Draw)
		{
			for (int32 Round = 0; Round < 3; ++Round)
			{
				Restart();
				for (int32 F = 0; F < Frames; ++F)
				{
					if (F > 0) Step();
					Draw(F);
				}
				Settle();
			}
		}
	};

	TSharedPtr<FJsonObject> Said(UMaterialInterface* M, ERHIFeatureLevel::Type Level)
	{
		TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
		const FMaterialResource* R = M ? M->GetMaterialResource(GShaderPlatformForFeatureLevel[Level]) : nullptr;
		const FString Errors = R ? FString::Join(R->GetCompileErrors(), TEXT(" | ")) : TEXT("no shader");
		O->SetStringField(TEXT("name"), M ? M->GetMaterial()->GetName() : TEXT("none"));
		O->SetStringField(TEXT("says"), Errors.IsEmpty() ? (R->IsCompilationFinished() ? TEXT("compiled") : TEXT("still compiling")) : Errors);
		return O;
	}

	// ------------------------------------------------------------------------------------------------------------------- the layers

	struct FLayer
	{
		FString Name, Kind;
		FName Emitter;
		int32 Handle = 0, Renderer = 0, Entry = 0, Most = 0, MostAt = 0;
		FShape Shape;
		FSheet Paint, Place;
		int32 PaintW = 0, PaintH = 0, PlaceW = 0, PlaceH = 0, PerPaint = 1, PerPlace = 1, Wide = 1;
		UTextureRenderTarget2D* PaintRT = nullptr;
		UTextureRenderTarget2D* PlaceRT = nullptr;
		TArray<TObjectPtr<UMaterialInterface>> Worn, PaintWorn, PlaceWorn;
		FVector2D Cells = FVector2D(1, 1);
		TSharedPtr<FJsonObject> About;
		FList Frames;
	};

	FString Attribute(const FNiagaraVariableAttributeBinding& B)
	{
		return B.GetParamMapBindableVariable().GetName().ToString();
	}

	void Bindings(const FJson& O, std::initializer_list<TPair<const TCHAR*, const FNiagaraVariableAttributeBinding*>> All)
	{
		FJson B = MakeShared<FJsonObject>();
		for (const auto& P : All) B->SetStringField(P.Key, Attribute(*P.Value));
		O->SetObjectField(TEXT("binds"), B);
	}

	/** One renderer, put into words; the materials it wears; what can't be taken over. */
	FJson About(UNiagaraRendererProperties* R, TArray<UMaterialInterface*>& Worn, TArray<UStaticMesh*>& Meshes)
	{
		FJson O = MakeShared<FJsonObject>();
		TSet<FString> Not;
		if (const UNiagaraMeshRendererProperties* M = Cast<UNiagaraMeshRendererProperties>(R))
		{
			O->SetStringField(TEXT("kind"), TEXT("mesh"));
			FList List;
			for (const FNiagaraMeshRendererMeshProperties& P : M->Meshes)
			{
				Meshes.Add(P.Mesh);
				FJson E = MakeShared<FJsonObject>();
				E->SetStringField(TEXT("mesh"), P.Mesh ? P.Mesh->GetPathName() : TEXT("none"));
				const FStaticMeshRenderData* Data = P.Mesh ? P.Mesh->GetRenderData() : nullptr;
				E->SetNumberField(TEXT("triangles"), Data && Data->LODResources.Num() ? Data->LODResources[0].GetNumTriangles() : 0);
				if (P.Mesh) { const FBox Box = P.Mesh->GetBoundingBox(); E->SetArrayField(TEXT("box"), Row({ Box.Min.X, Box.Min.Y, Box.Min.Z, Box.Max.X, Box.Max.Y, Box.Max.Z })); }
				List.Add(MakeShared<FJsonValueObject>(E));
				if (!P.Mesh) Not.Add(TEXT("its mesh comes from a parameter"));
			}
			O->SetArrayField(TEXT("meshes"), List);
			UStaticMesh* First = Meshes.Num() ? Meshes[0] : nullptr;
			const int32 Slots = First ? First->GetStaticMaterials().Num() : 0;
			for (int32 K = 0; K < Slots; ++K)
			{
				UMaterialInterface* W = M->bOverrideMaterials && M->OverrideMaterials.IsValidIndex(K) ? M->OverrideMaterials[K].ExplicitMat.Get() : nullptr;
				Worn.Add(W ? W : First->GetMaterial(K));
			}
			O->SetStringField(TEXT("facing"), Enum(TEXT("ENiagaraMeshFacingMode"), (int64)M->FacingMode));
			if ((int32)M->FacingMode >= 2) Not.Add(TEXT("a mesh that turns to the camera: baked as it faces the bake's camera"));
			if (M->bEnableMeshFlipbook) Not.Add(TEXT("a mesh flipbook: only its first mesh"));
			Bindings(O, { { TEXT("position"), &M->PositionBinding }, { TEXT("color"), &M->ColorBinding }, { TEXT("velocity"), &M->VelocityBinding }, { TEXT("orientation"), &M->MeshOrientationBinding },
				{ TEXT("scale"), &M->ScaleBinding }, { TEXT("meshIndex"), &M->MeshIndexBinding }, { TEXT("visibility"), &M->RendererVisibilityTagBinding } });
			O->SetNumberField(TEXT("visibility"), M->RendererVisibility);
			O->SetNumberField(TEXT("sortHint"), M->SortOrderHint);
		}
		else if (const UNiagaraSpriteRendererProperties* P = Cast<UNiagaraSpriteRendererProperties>(R))
		{
			O->SetStringField(TEXT("kind"), TEXT("sprite"));
			Worn.Add(P->Material);
			O->SetStringField(TEXT("facing"), Enum(TEXT("ENiagaraSpriteFacingMode"), (int64)P->FacingMode));
			O->SetStringField(TEXT("alignment"), Enum(TEXT("ENiagaraSpriteAlignment"), (int64)P->Alignment));
			O->SetArrayField(TEXT("pivot"), Row({ P->PivotInUVSpace.X, P->PivotInUVSpace.Y }));
			O->SetArrayField(TEXT("cells"), Row({ P->SubImageSize.X, P->SubImageSize.Y }));
			Bindings(O, { { TEXT("position"), &P->PositionBinding }, { TEXT("color"), &P->ColorBinding }, { TEXT("velocity"), &P->VelocityBinding }, { TEXT("rotation"), &P->SpriteRotationBinding },
				{ TEXT("size"), &P->SpriteSizeBinding }, { TEXT("facingVector"), &P->SpriteFacingBinding }, { TEXT("alignmentVector"), &P->SpriteAlignmentBinding },
				{ TEXT("subImage"), &P->SubImageIndexBinding }, { TEXT("cameraOffset"), &P->CameraOffsetBinding }, { TEXT("pivot"), &P->PivotOffsetBinding },
				{ TEXT("visibility"), &P->RendererVisibilityTagBinding } });
			O->SetNumberField(TEXT("visibility"), P->RendererVisibility);
			O->SetNumberField(TEXT("sortHint"), P->SortOrderHint);
		}
		else
		{
			O->SetStringField(TEXT("kind"), R->IsA<UNiagaraRibbonRendererProperties>() ? TEXT("ribbon") : R->IsA<UNiagaraLightRendererProperties>() ? TEXT("light") : TEXT("other"));
			O->SetStringField(TEXT("class"), R->GetClass()->GetName());
			Not.Add(TEXT("this kind of renderer isn't taken over"));
		}
		O->SetBoolField(TEXT("enabled"), R->GetIsEnabled());
		FList Wears;
		for (UMaterialInterface* W : Worn)
		{
			FJson E = MakeShared<FJsonObject>();
			E->SetStringField(TEXT("material"), W ? W->GetPathName() : TEXT("none"));
			if (W)
			{
				E->SetStringField(TEXT("blend"), Enum(TEXT("EBlendMode"), (int64)W->GetBlendMode()));
				E->SetBoolField(TEXT("twoSided"), W->IsTwoSided());
				E->SetBoolField(TEXT("unlit"), W->GetShadingModels().IsUnlit());
				E->SetNumberField(TEXT("clip"), W->GetOpacityMaskClipValue());
			}
			Trouble(W, R->IsA<UNiagaraMeshRendererProperties>(), Not);
			const UNiagaraSpriteRendererProperties* Sp = Cast<UNiagaraSpriteRendererProperties>(R);
			if (Sp && W && (Sp->SubImageSize.X > 1.01 || Sp->SubImageSize.Y > 1.01))
			{
				for (const UMaterialExpression* X : W->GetMaterial()->GetExpressions())
					if (X && X->GetClass()->GetName() == TEXT("MaterialExpressionParticleRandom")) Not.Add(TEXT("its material uses the particle's random number and a sheet of pictures at once: the random number is lost"));
			}
			Wears.Add(MakeShared<FJsonValueObject>(E));
		}
		O->SetArrayField(TEXT("wears"), Wears);
		FList Says;
		for (const FString& T : Not) Says.Add(S(T));
		O->SetArrayField(TEXT("notes"), Says);
		return O;
	}

	/** A mesh renderer that stands in for a layer: the same particles and bindings, another mesh and other materials. */
	UNiagaraMeshRendererProperties* StandIn(UNiagaraEmitter* E, UNiagaraRendererProperties* From, UStaticMesh* Mesh, int32 Entry, const TArray<TObjectPtr<UMaterialInterface>>& Worn, bool bCells)
	{
		UNiagaraMeshRendererProperties* R;
		if (UNiagaraMeshRendererProperties* M = Cast<UNiagaraMeshRendererProperties>(From))
		{
			R = DuplicateObject<UNiagaraMeshRendererProperties>(M, E);
			const FNiagaraMeshRendererMeshProperties Was = M->Meshes[Entry];
			R->Meshes.SetNum(1);
			R->Meshes[0] = Was;
			R->Meshes[0].Mesh = Mesh;
			R->bEnableMeshFlipbook = false;
		}
		else
		{
			const UNiagaraSpriteRendererProperties* P = CastChecked<UNiagaraSpriteRendererProperties>(From);
			R = NewObject<UNiagaraMeshRendererProperties>(E);
			R->SourceMode = P->SourceMode;
			R->PositionBinding = P->PositionBinding;
			R->ColorBinding = P->ColorBinding;
			R->VelocityBinding = P->VelocityBinding;
			R->SubImageIndexBinding = P->SubImageIndexBinding;
			R->DynamicMaterialBinding = P->DynamicMaterialBinding;
			R->DynamicMaterial1Binding = P->DynamicMaterial1Binding;
			R->DynamicMaterial2Binding = P->DynamicMaterial2Binding;
			R->DynamicMaterial3Binding = P->DynamicMaterial3Binding;
			R->MaterialRandomBinding = bCells ? P->SubImageIndexBinding : P->MaterialRandomBinding;
			R->NormalizedAgeBinding = P->NormalizedAgeBinding;
			R->RendererVisibilityTagBinding = P->RendererVisibilityTagBinding;
			R->RendererVisibility = P->RendererVisibility;
			R->MaterialParameters = P->MaterialParameters;
			R->SubImageSize = P->SubImageSize;
			R->bSubImageBlend = P->bSubImageBlend;
			R->Meshes.SetNum(1);
			R->Meshes[0].Mesh = Mesh;
		}
		R->SortMode = ENiagaraSortMode::None;
		R->bEnableFrustumCulling = false;
		R->bEnableCameraDistanceCulling = false;
		R->bCastShadows = false;
		R->bOverrideMaterials = true;
		R->OverrideMaterials.Reset();
		for (UMaterialInterface* W : Worn)
		{
			FNiagaraMeshMaterialOverride O;
			O.ExplicitMat = W;
			R->OverrideMaterials.Add(O);
		}
		R->UpdateMICs();
		return R;
	}

	/** What every particle of these emitters carried, in every recorded frame. */
	FJson Carried(UNiagaraSimCache* Cache, UNiagaraSystem* Sys, const TArray<FName>& Names, FBlocks& Sim)
	{
		FJson Emitters = MakeShared<FJsonObject>();
		for (const FName& Emitter : Names)
		{
			const int32 E = Cache->GetEmitterIndex(Emitter);
			if (E == INDEX_NONE) continue;
			FJson Att = MakeShared<FJsonObject>();
			TArray<FNiagaraSimCacheVariable> Vars;
			Cache->ForEachEmitterAttribute(E, [&](const FNiagaraSimCacheVariable& V) { Vars.Add(V); return true; });
			for (const FNiagaraSimCacheVariable& V : Vars)
			{
				const FName Name = V.Variable.GetName();
				TArray<float> All;
				for (int32 F = 0; F < Cache->GetNumFrames(); ++F)
				{
					TArray<float> Fl;
					TArray<FFloat16> Ha;
					TArray<int32> In;
					Cache->ReadAttribute(Fl, Ha, In, Name, Emitter, F);
					All.Append(Fl);
					for (const FFloat16& X : Ha) All.Add(X.GetFloat());
					for (int32 X : In) All.Add((float)X);
				}
				FJson O = MakeShared<FJsonObject>();
				O->SetStringField(TEXT("type"), V.Variable.GetType().GetName());
				O->SetNumberField(TEXT("width"), V.FloatCount + V.HalfCount + V.Int32Count);
				O->SetArrayField(TEXT("data"), Sim.Add(All.GetData(), (int64)All.Num() * sizeof(float)));
				Att->SetObjectField(Name.ToString(), O);
			}
			FList Many;
			for (int32 F = 0; F < Cache->GetNumFrames(); ++F) Many.Add(N(Cache->GetEmitterNumInstances(E, F)));
			FJson O = MakeShared<FJsonObject>();
			O->SetArrayField(TEXT("alive"), Many);
			O->SetObjectField(TEXT("attributes"), Att);
			for (FNiagaraEmitterHandle& H : Sys->GetEmitterHandles())
			{
				if (H.GetName() == Emitter && H.GetEmitterData()) O->SetBoolField(TEXT("local"), H.GetEmitterData()->bLocalSpace);
			}
			Emitters->SetObjectField(Emitter.ToString(), O);
		}
		return Emitters;
	}
}

using namespace N2R;

FString UN2RLibrary::Describe(UNiagaraSystem* System)
{
	FJson Rep = MakeShared<FJsonObject>();
	if (!System) { Rep->SetStringField(TEXT("error"), TEXT("no such system")); return Text(Rep); }
	System->WaitForCompilationComplete(true, false);
	Rep->SetStringField(TEXT("system"), System->GetPathName());
	Rep->SetNumberField(TEXT("warmup"), System->GetWarmupTime());
	FList Emitters;
	for (FNiagaraEmitterHandle& H : System->GetEmitterHandles())
	{
		FJson O = MakeShared<FJsonObject>();
		O->SetStringField(TEXT("name"), H.GetName().ToString());
		O->SetBoolField(TEXT("enabled"), H.GetIsEnabled());
		FVersionedNiagaraEmitterData* D = H.GetEmitterData();
		if (!D) { O->SetStringField(TEXT("note"), TEXT("a lightweight emitter: not taken over; turn it into a full one first")); Emitters.Add(MakeShared<FJsonValueObject>(O)); continue; }
		O->SetBoolField(TEXT("local"), D->bLocalSpace);
		O->SetBoolField(TEXT("gpu"), D->SimTarget == ENiagaraSimTarget::GPUComputeSim);
		FList Renderers;
		for (UNiagaraRendererProperties* R : D->GetRenderers())
		{
			TArray<UMaterialInterface*> Worn;
			TArray<UStaticMesh*> Meshes;
			Renderers.Add(MakeShared<FJsonValueObject>(About(R, Worn, Meshes)));
		}
		O->SetArrayField(TEXT("renderers"), Renderers);
		Emitters.Add(MakeShared<FJsonValueObject>(O));
	}
	Rep->SetArrayField(TEXT("emitters"), Emitters);
	return Text(Rep);
}

FString UN2RLibrary::Trace(UNiagaraSystem* System, const FString& SettingsPath)
{
	FJson Rep = MakeShared<FJsonObject>();
	TSharedPtr<FJsonObject> Set = ReadJson(SettingsPath);
	if (!System || !Set.IsValid()) { Rep->SetStringField(TEXT("error"), TEXT("no system or no settings")); return Text(Rep); }
	const FString Out = Set->GetStringField(TEXT("out"));
	IFileManager::Get().MakeDirectory(*Out, true);
	const int32 Frames = (int32)Num(Set, TEXT("frames"), 600);
	TArray<FString> Notes;
	UNiagaraSystem* Sys = Repeatable(System, (int32)Num(Set, TEXT("seed"), 0) + 100, Notes);
	FGCObjectScopeGuard Keep(Sys);
	if (Sys != System) Without(Sys, Set);
	Sys->RequestCompile(true);
	Sys->WaitForCompilationComplete(true, false);
	FStage Stage(Sys, Set);
	UNiagaraSimCache* Cache = NewObject<UNiagaraSimCache>(GetTransientPackage());
	FGCObjectScopeGuard KeepCache(Cache);
	Stage.Restart();
	Cache->BeginWrite(FNiagaraSimCacheCreateParameters(), Stage.NC);
	FList Kept;
	for (int32 F = 0; F < Frames; ++F)
	{
		if (F > 0) Stage.Step();
		Kept.Add(N(Cache->WriteFrame(Stage.NC) ? Cache->GetNumFrames() - 1 : -1));
	}
	Cache->EndWrite();
	Stage.NC->DeactivateImmediate();
	FList List;
	TArray<FName> Names;
	for (FNiagaraEmitterHandle& H : Sys->GetEmitterHandles())
	{
		FVersionedNiagaraEmitterData* D = H.GetEmitterData();
		if (!H.GetIsEnabled() || !D) continue;
		Names.AddUnique(H.GetName());
		int32 Place = -1;
		for (UNiagaraRendererProperties* R : D->GetRenderers())
		{
			++Place;
			TArray<UMaterialInterface*> Worn;
			TArray<UStaticMesh*> Meshes;
			FJson O = MakeShared<FJsonObject>();
			O->SetStringField(TEXT("name"), Clean(H.GetName().ToString()) + (D->GetRenderers().Num() > 1 ? FString::Printf(TEXT("_%d"), Place) : FString()));
			O->SetStringField(TEXT("emitter"), H.GetName().ToString());
			O->SetObjectField(TEXT("about"), About(R, Worn, Meshes));
			List.Add(MakeShared<FJsonValueObject>(O));
		}
	}
	FBlocks Sim(Out, TEXT("particles.bin"));
	FJson Take = MakeShared<FJsonObject>();
	Take->SetStringField(TEXT("system"), System->GetPathName());
	Take->SetNumberField(TEXT("frames"), Frames);
	Take->SetArrayField(TEXT("kept"), Kept);
	Take->SetNumberField(TEXT("fps"), Num(Set, TEXT("fps"), 60));
	Take->SetArrayField(TEXT("offset"), Row(Vec(Set, TEXT("offset"))));
	Take->SetObjectField(TEXT("emitters"), Carried(Cache, Sys, Names, Sim));
	Take->SetArrayField(TEXT("renderers"), List);
	Sim.File->Close();
	FFileHelper::SaveStringToFile(Text(Take), *(Out / TEXT("trace.json")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	FList Says;
	for (const FString& T : Notes) Says.Add(S(T));
	Rep->SetArrayField(TEXT("notes"), Says);
	Rep->SetNumberField(TEXT("frames"), Frames);
	return Text(Rep);
}

FString UN2RLibrary::Film(UNiagaraSystem* System, const FString& SettingsPath)
{
	FJson Rep = MakeShared<FJsonObject>();
	TSharedPtr<FJsonObject> Set = ReadJson(SettingsPath);
	if (!System || !Set.IsValid()) { Rep->SetStringField(TEXT("error"), TEXT("no system or no settings")); return Text(Rep); }
	const FString Out = Set->GetStringField(TEXT("out"));
	IFileManager::Get().MakeDirectory(*Out, true);
	TArray<FString> Notes;
	UNiagaraSystem* Sys = Set->HasField(TEXT("as_is")) ? System : Repeatable(System, (int32)Num(Set, TEXT("seed"), 0) + 100, Notes);
	FGCObjectScopeGuard Keep(Sys);
	if (Sys != System) Without(Sys, Set);
	Sys->RequestCompile(true);
	Sys->WaitForCompilationComplete(true, false);
	const int32 W = (int32)Num(Set, TEXT("width"), 1080), H = (int32)Num(Set, TEXT("height"), 1080);
	const FList& Shots = Set->GetArrayField(TEXT("shots")); // each: [tick, x, y, z, target x, y, z, field of view], ticks never going back
	FStage Stage(Sys, Set);
	// "smooth": each picture is drawn this many times larger each way and brought down again, so edges are as soft as a game shows them.
	// Hot pixels are weighed down first, as a renderer does when it smooths edges, or one white pixel would swallow its dark neighbours.
	const int32 Fine = FMath::Clamp((int32)Num(Set, TEXT("smooth"), 1), 1, 4);
	UTextureRenderTarget2D* RT = FStage::Target(W * Fine, H * Fine);
	FGCObjectScopeGuard KeepRT(RT);
	TArray<FFloat16Color> Px, Small;
	auto Shrunk = [&]() -> const TArray<FFloat16Color>&
	{
		if (Fine == 1) return Px;
		Small.SetNumUninitialized(W * H);
		for (int32 Y = 0; Y < H; ++Y)
		{
			for (int32 X = 0; X < W; ++X)
			{
				float R = 0, G = 0, B = 0, A = 0, All = 0;
				for (int32 V = 0; V < Fine; ++V)
				{
					const FFloat16Color* Row = &Px[(Y * Fine + V) * W * Fine + X * Fine];
					for (int32 U = 0; U < Fine; ++U)
					{
						const float r = FMath::Max(Row[U].R.GetFloat(), 0.f), g = FMath::Max(Row[U].G.GetFloat(), 0.f), b = FMath::Max(Row[U].B.GetFloat(), 0.f);
						const float Weight = 1.f / (1.f + FMath::Max3(r, g, b));
						R += r * Weight; G += g * Weight; B += b * Weight; A += Row[U].A.GetFloat(); All += Weight;
					}
				}
				FFloat16Color& O = Small[Y * W + X];
				O.R = R / All; O.G = G / All; O.B = B / All; O.A = A / (Fine * Fine);
			}
		}
		return Small;
	};
	FStage::Settle();
	auto Aim = [&](int32 K)
	{
		const FList& C = Shots[K]->AsArray();
		Stage.Aim(FVector(C[1]->AsNumber(), C[2]->AsNumber(), C[3]->AsNumber()), FVector(C[4]->AsNumber(), C[5]->AsNumber(), C[6]->AsNumber()), (float)C[7]->AsNumber());
	};
	Aim(0);
	const int32 Life = (int32)Shots.Last()->AsArray()[0]->AsNumber() + 1, Every = FMath::Max(1, Life / 24);
	Stage.Warm(Life, [&](int32 F) { if (F % Every == 0) Stage.Shoot(RT, false, Px); });
	Stage.Restart();
	TUniquePtr<FArchive> File(IFileManager::Get().CreateFileWriter(*(Out / TEXT("film.f16"))));
	int32 Now = 0, Drawn = 0;
	for (int32 K = 0; K < Shots.Num(); ++K)
	{
		const int32 Want = (int32)Shots[K]->AsArray()[0]->AsNumber();
		for (; Now < Want; ++Now) Stage.Step();
		Aim(K);
		Stage.Shoot(RT, false, Px);
		const TArray<FFloat16Color>& Kept = Shrunk();
		File->Serialize(const_cast<FFloat16Color*>(Kept.GetData()), Kept.Num() * sizeof(FFloat16Color));
		for (int32 J = 0; J < Px.Num(); J += 7) if (Px[J].R.GetFloat() + Px[J].G.GetFloat() + Px[J].B.GetFloat() > .01f) { ++Drawn; break; }
	}
	File->Close();
	Rep->SetNumberField(TEXT("pictures"), Shots.Num());
	Rep->SetNumberField(TEXT("pictures that show it"), Drawn);
	Rep->SetNumberField(TEXT("width"), W);
	Rep->SetNumberField(TEXT("height"), H);
	FList Says;
	for (const FString& T : Notes) Says.Add(S(T));
	Rep->SetArrayField(TEXT("notes"), Says);
	Stage.NC->DeactivateImmediate();
	return Text(Rep);
}

FString UN2RLibrary::Bake(UNiagaraSystem* System, const FString& SettingsPath)
{
	FJson Rep = MakeShared<FJsonObject>();
	TSharedPtr<FJsonObject> Set = ReadJson(SettingsPath);
	if (!System || !Set.IsValid()) { Rep->SetStringField(TEXT("error"), TEXT("no system or no settings")); return Text(Rep); }
	const FString Out = Set->GetStringField(TEXT("out"));
	IFileManager::Get().MakeDirectory(*Out, true);
	const int32 Frames = (int32)Num(Set, TEXT("frames"), 60);
	const int32 Sheet = (int32)Num(Set, TEXT("sheet"), 2048);
	const FVector Eye = Vec(Set, TEXT("eye")), Aim = Vec(Set, TEXT("aim"));
	const TSharedPtr<FJsonObject>* Sizes = nullptr;
	Set->TryGetObjectField(TEXT("tiles"), Sizes);
	const FList* Only = nullptr;
	Set->TryGetArrayField(TEXT("only"), Only);
	TArray<FString> Notes;

	// the copy, and what it is made of
	UNiagaraSystem* Sys = Repeatable(System, (int32)Num(Set, TEXT("seed"), 0) + 100, Notes);
	FGCObjectScopeGuard Keep(Sys);
	if (Sys != System) Without(Sys, Set);
	TArray<FLayer> Layers;
	TArray<TPair<UNiagaraRendererProperties*, FGuid>> Originals;
	FList Skipped;
	int32 Which = -1;
	for (FNiagaraEmitterHandle& H : Sys->GetEmitterHandles())
	{
		++Which;
		FVersionedNiagaraEmitterData* D = H.GetEmitterData();
		if (!H.GetIsEnabled()) continue;
		if (!D) { Skipped.Add(S(H.GetName().ToString() + TEXT(": a lightweight emitter"))); continue; }
		int32 Place = -1;
		for (UNiagaraRendererProperties* R : D->GetRenderers())
		{
			++Place;
			if (!R || !R->GetIsEnabled()) continue;
			TArray<UMaterialInterface*> Worn;
			TArray<UStaticMesh*> Meshes;
			FJson O = About(R, Worn, Meshes);
			const FString Kind = O->GetStringField(TEXT("kind"));
			const FString Name = Clean(H.GetName().ToString()) + (D->GetRenderers().Num() > 1 ? FString::Printf(TEXT("_%d"), Place) : FString());
			if (Kind != TEXT("mesh") && Kind != TEXT("sprite")) { Skipped.Add(S(Name + TEXT(": a ") + Kind + TEXT(" renderer"))); continue; }
			const int32 Entries = Kind == TEXT("mesh") ? Meshes.Num() : 1;
			for (int32 E = 0; E < Entries; ++E)
			{
				FLayer L;
				L.Name = Name + (Entries > 1 ? FString::Printf(TEXT("_m%d"), E) : FString());
				if (Only && !Only->ContainsByPredicate([&](const TSharedPtr<FJsonValue>& V) { return V->AsString() == L.Name; })) continue;
				L.Kind = Kind;
				L.Emitter = H.GetName();
				L.Handle = Which;
				L.Renderer = Place;
				L.Entry = E;
				L.About = O;
				for (UMaterialInterface* W : Worn) L.Worn.Add(W);
				if (Kind == TEXT("mesh") && !ReadShape(Meshes[E], L.Shape)) { Skipped.Add(S(L.Name + TEXT(": its mesh can't be read"))); continue; }
				if (const UNiagaraSpriteRendererProperties* P = Cast<UNiagaraSpriteRendererProperties>(R)) L.Cells = P->SubImageSize;
				if (L.Worn.Num() == 0 || L.Worn.Contains(nullptr)) { Skipped.Add(S(L.Name + TEXT(": no material"))); continue; }
				Layers.Add(L);
			}
		}
	}

	// how many particles each has at most: once through, unseen
	Sys->RequestCompile(true);
	Sys->WaitForCompilationComplete(true, false);
	FList Counts;
	{
		FStage Stage(Sys, Set);
		UNiagaraSimCache* Cache = NewObject<UNiagaraSimCache>(GetTransientPackage());
		FGCObjectScopeGuard KeepCache(Cache);
		Stage.Restart();
		Cache->BeginWrite(FNiagaraSimCacheCreateParameters(), Stage.NC);
		Cache->WriteFrame(Stage.NC);
		for (int32 F = 1; F < Frames; ++F) { Stage.Step(); Cache->WriteFrame(Stage.NC); }
		Cache->EndWrite();
		for (FLayer& L : Layers)
		{
			const int32 E = Cache->GetEmitterIndex(L.Emitter);
			for (int32 F = 0; F < Cache->GetNumFrames(); ++F)
			{
				const int32 Many = E == INDEX_NONE ? 0 : Cache->GetEmitterNumInstances(E, F);
				if (Many > L.Most) { L.Most = Many; L.MostAt = F; }
			}
		}
		Stage.NC->DeactivateImmediate();
	}
	for (int32 K = Layers.Num() - 1; K >= 0; --K)
	{
		if (Layers[K].Most == 0) { Skipped.Add(S(Layers[K].Name + TEXT(": never has a particle in this take"))); Layers.RemoveAt(K); }
	}

	// each layer's sheets, meshes and materials, standing side by side far from the effect, turned the way the review camera looks
	const FVector Look = (Aim - Eye).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	const FVector Right = (FVector::UpVector ^ Look).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector), Up = (Look ^ Right).GetSafeNormal();
	double Along = 0;
	const double Far = 20000.;
	for (FNiagaraEmitterHandle& H : Sys->GetEmitterHandles())
	{
		if (FVersionedNiagaraEmitterData* D = H.GetEmitterData())
		{
			TArray<UNiagaraRendererProperties*> All;
			for (UNiagaraRendererProperties* R : D->GetRenderers()) All.Add(R);
			for (UNiagaraRendererProperties* R : All) Originals.Add({ R, H.GetInstance().Version });
		}
	}
	for (FLayer& L : Layers)
	{
		FNiagaraEmitterHandle& H = Sys->GetEmitterHandles()[L.Handle];
		const FVersionedNiagaraEmitter E = H.GetInstance();
		UNiagaraRendererProperties* From = H.GetEmitterData()->GetRenderers()[L.Renderer];
		if (L.Kind == TEXT("sprite")) L.Shape = Square(Right, Up);
		// a tile's size: what was asked for, else as large as lets every particle of the layer stand on one sheet
		double Side = FMath::Clamp(Sheet / FMath::CeilToDouble(FMath::Sqrt((double)L.Most)), 32., L.Kind == TEXT("sprite") ? 256. : 508.);
		if (Sizes) Side = Num(*Sizes, *L.Name, Num(*Sizes, *L.Kind, Side));
		const double Wide = FMath::Sqrt((double)L.Shape.Aspect);
		L.Paint.TileW = FMath::Clamp(FMath::RoundToInt32(Side * Wide / 4) * 4, 8, Sheet);
		L.Paint.TileH = FMath::Clamp(FMath::RoundToInt32(Side / Wide / 4) * 4, 8, Sheet);
		const FList* Both = nullptr; // (two numbers: this wide and this high, as they are; such a picture may be larger than a sheet)
		if (Sizes && ((*Sizes)->TryGetArrayField(L.Name, Both) || (*Sizes)->TryGetArrayField(L.Kind, Both)) && Both && Both->Num() == 2)
		{
			L.Paint.TileW = FMath::Clamp(FMath::RoundToInt32((*Both)[0]->AsNumber() / 4) * 4, 8, 4096);
			L.Paint.TileH = FMath::Clamp(FMath::RoundToInt32((*Both)[1]->AsNumber() / 4) * 4, 8, 4096);
		}
		L.Paint.Cols = FMath::Clamp(Sheet / L.Paint.TileW, 1, L.Most);
		const int32 Rows = FMath::Clamp(Sheet / L.Paint.TileH, 1, FMath::DivideAndRoundUp(L.Most, L.Paint.Cols));
		L.PerPaint = L.Paint.Cols * Rows;
		L.PaintW = L.Paint.Cols * L.Paint.TileW;
		L.PaintH = Rows * L.Paint.TileH;
		L.Paint.Right = Right;
		L.Paint.Up = Up;
		L.Paint.At = Look * Far + Right * Along;
		Along += L.PaintW + 512;
		for (UMaterialInterface* W : L.Worn) L.PaintWorn.Add(PaintCopy(W, L.Paint, Eye, L.Cells));
		E.Emitter->AddRenderer(StandIn(E.Emitter, From, PaintMesh(L.Shape), L.Entry, L.PaintWorn, L.Cells.X > 1.01 || L.Cells.Y > 1.01), E.Version);
		if (L.Kind == TEXT("mesh"))
		{
			const int32 Points = L.Shape.Points.Num();
			L.Wide = FMath::Clamp(FMath::CeilToInt32(FMath::Sqrt(Points / 2.)), 1, Sheet / 4);
			L.Place.TileW = L.Wide * 4;
			L.Place.TileH = FMath::DivideAndRoundUp(Points, L.Wide) * 2;
			L.Place.Cols = FMath::Clamp(Sheet / L.Place.TileW, 1, L.Most);
			const int32 Down = FMath::Clamp(Sheet / L.Place.TileH, 1, FMath::DivideAndRoundUp(L.Most, L.Place.Cols));
			L.PerPlace = L.Place.Cols * Down;
			L.PlaceW = L.Place.Cols * L.Place.TileW;
			L.PlaceH = Down * L.Place.TileH;
			L.Place.Right = Right;
			L.Place.Up = Up;
			L.Place.At = Look * Far + Right * Along;
			Along += L.PlaceW + 512;
			for (UMaterialInterface* W : L.Worn) L.PlaceWorn.Add(PlaceCopy(W, L.Place, Eye));
			E.Emitter->AddRenderer(StandIn(E.Emitter, From, PlaceMesh(L.Shape, L.Wide), L.Entry, L.PlaceWorn, false), E.Version);
			L.PlaceRT = FStage::Target(L.PlaceW, L.PlaceH);
			L.PlaceRT->AddToRoot();
		}
		L.PaintRT = FStage::Target(L.PaintW, L.PaintH);
		L.PaintRT->AddToRoot();
	}
	for (const auto& P : Originals) P.Key->SetIsEnabled(false);
	Sys->RequestCompile(true);
	Sys->WaitForCompilationComplete(true, false);

	// the take
	FStage Stage(Sys, Set);
	FStage::Settle();
	TArray<FFloat16Color> B, Wh;
	auto Shot = [&](const FSheet& S, int32 W, int32 H, int32 Page, UTextureRenderTarget2D* RT, bool bWhite, TArray<FFloat16Color>& To)
	{
		Stage.AimFlat(S, W, H, Page * H);
		Stage.Shoot(RT, bWhite, To);
	};
	Stage.Warm(Frames, [&](int32 F)
	{
		for (FLayer& L : Layers)
		{
			if (L.MostAt != F) continue;
			Shot(L.Paint, L.PaintW, L.PaintH, 0, L.PaintRT, false, B);
			Shot(L.Paint, L.PaintW, L.PaintH, 0, L.PaintRT, true, B);
			if (L.PlaceRT) Shot(L.Place, L.PlaceW, L.PlaceH, 0, L.PlaceRT, false, B);
		}
	});
	if (Set->HasField(TEXT("watch")))
	{
		// (to find a fault: the review camera's own view of the stand-ins, and a wide one of the sheets)
		UTextureRenderTarget2D* RT = FStage::Target(960, 540);
		FGCObjectScopeGuard KeepRT(RT);
		TUniquePtr<FArchive> File(IFileManager::Get().CreateFileWriter(*(Out / TEXT("watch.f16"))));
		Stage.Restart();
		for (int32 F = 0; F < (int32)Num(Set, TEXT("watch"), 0); ++F) Stage.Step();
		const FVector Mid = Look * Far + Right * (Along * .5);
		for (int32 K = 0; K < 2; ++K)
		{
			if (K == 0) Stage.Aim(Eye, Aim, 60.f); else Stage.Aim(Mid - Look * Along * .5, Mid, 90.f);
			Stage.Shoot(RT, false, B);
			File->Serialize(B.GetData(), B.Num() * sizeof(FFloat16Color));
		}
		File->Close();
		FList Seen;
		if (FNiagaraSystemInstanceControllerPtr C = Stage.NC->GetSystemInstanceController())
		{
			if (FNiagaraSystemInstance* I = C->GetSystemInstance_Unsafe())
			{
				for (const auto& E : I->GetEmitters())
				{
					E->ForEachEnabledRenderer([&](const UNiagaraRendererProperties* R)
					{
						const UNiagaraMeshRendererProperties* M = Cast<UNiagaraMeshRendererProperties>(R);
						TArray<UMaterialInterface*> Mats;
						R->GetUsedMaterials(&E.Get(), Mats);
						FString Line = E->GetEmitterHandle().GetName().ToString() + TEXT(" ") + R->GetName();
						if (M && M->Meshes.Num() && M->Meshes[0].Mesh) Line += FString::Printf(TEXT(" mesh %s, %d points"), *M->Meshes[0].Mesh->GetName(), M->Meshes[0].Mesh->GetRenderData() ? M->Meshes[0].Mesh->GetRenderData()->LODResources[0].GetNumVertices() : -1);
						for (UMaterialInterface* W : Mats) Line += TEXT(", wears ") + (W ? W->GetName() : TEXT("nothing"));
						Seen.Add(S(Line));
					});
				}
			}
		}
		Rep->SetArrayField(TEXT("watched"), Seen);
	}
	FList Materials;
	for (FLayer& L : Layers)
	{
		for (UMaterialInterface* W : L.PaintWorn) Materials.Add(MakeShared<FJsonValueObject>(Said(W, Stage.World->GetFeatureLevel())));
		for (UMaterialInterface* W : L.PlaceWorn) Materials.Add(MakeShared<FJsonValueObject>(Said(W, Stage.World->GetFeatureLevel())));
	}

	UNiagaraSimCache* Cache = NewObject<UNiagaraSimCache>(GetTransientPackage());
	FGCObjectScopeGuard KeepCache(Cache);
	Stage.Restart();
	Cache->BeginWrite(FNiagaraSimCacheCreateParameters(), Stage.NC);
	TArray<TUniquePtr<FBlocks>> Files;
	FList Kept; // each frame's place in the recorded particles; -1 when the effect is over
	for (const FLayer& L : Layers) Files.Add(MakeUnique<FBlocks>(Out, L.Name + TEXT(".bin")));
	for (int32 F = 0; F < Frames; ++F)
	{
		if (F > 0) Stage.Step();
		const int32 At = Cache->WriteFrame(Stage.NC) ? Cache->GetNumFrames() - 1 : -1;
		Kept.Add(N(At));
		for (int32 K = 0; K < Layers.Num(); ++K)
		{
			FLayer& L = Layers[K];
			const int32 E = Cache->GetEmitterIndex(L.Emitter);
			const int32 Alive = E == INDEX_NONE || At < 0 ? 0 : Cache->GetEmitterNumInstances(E, At);
			FJson O = MakeShared<FJsonObject>();
			O->SetNumberField(TEXT("alive"), Alive);
			FList Paints, Places;
			for (int32 Page = 0; Page * L.PerPaint < Alive; ++Page)
			{
				Shot(L.Paint, L.PaintW, L.PaintH, Page, L.PaintRT, false, B);
				Shot(L.Paint, L.PaintW, L.PaintH, Page, L.PaintRT, true, Wh);
				const int32 Rows = FMath::DivideAndRoundUp(FMath::Min(Alive - Page * L.PerPaint, L.PerPaint), L.Paint.Cols) * L.Paint.TileH;
				const int32 Count = Rows * L.PaintW;
				for (int32 J = 0; J < Count; ++J)
				{
					const FLinearColor X(B[J]), Y(Wh[J]);
					const float Cover = FMath::Clamp(1.f - ((Y.R - X.R) + (Y.G - X.G) + (Y.B - X.B)) / 3.f, 0.f, 1.f);
					B[J].A = FFloat16(Cover < .002f ? 0.f : Cover);
				}
				Paints.Add(MakeShared<FJsonValueArray>(Files[K]->Add(B.GetData(), (int64)Count * sizeof(FFloat16Color))));
			}
			for (int32 Page = 0; L.PlaceRT && Page * L.PerPlace < Alive; ++Page)
			{
				Shot(L.Place, L.PlaceW, L.PlaceH, Page, L.PlaceRT, false, B);
				const int32 Rows = FMath::DivideAndRoundUp(FMath::Min(Alive - Page * L.PerPlace, L.PerPlace), L.Place.Cols) * L.Place.TileH;
				// (of each square only its two middle pixels are kept: whole steps, and the rest)
				TArray<FFloat16> Keep6;
				Keep6.Reserve(Rows / 2 * (L.PlaceW / 4) * 6);
				for (int32 Y = 0; Y < Rows; Y += 2) for (int32 X = 0; X < L.PlaceW; X += 4)
				{
					const FFloat16Color& W = B[Y * L.PlaceW + X + 1];
					const FFloat16Color& Rst = B[Y * L.PlaceW + X + 2];
					Keep6.Append({ W.R, W.G, W.B, Rst.R, Rst.G, Rst.B });
				}
				Places.Add(MakeShared<FJsonValueArray>(Files[K]->Add(Keep6.GetData(), (int64)Keep6.Num() * sizeof(FFloat16))));
			}
			O->SetArrayField(TEXT("paint"), Paints);
			O->SetArrayField(TEXT("place"), Places);
			L.Frames.Add(MakeShared<FJsonValueObject>(O));
		}
	}
	Cache->EndWrite();

	// what every particle carried
	FBlocks Sim(Out, TEXT("particles.bin"));
	TArray<FName> Names;
	for (const FLayer& L : Layers) Names.AddUnique(L.Emitter);
	FJson Emitters = Carried(Cache, Sys, Names, Sim);

	// the index of it all
	FJson Take = MakeShared<FJsonObject>();
	Take->SetStringField(TEXT("system"), System->GetPathName());
	Take->SetNumberField(TEXT("frames"), Frames);
	Take->SetArrayField(TEXT("kept"), Kept);
	Take->SetNumberField(TEXT("fps"), Num(Set, TEXT("fps"), 60));
	Take->SetArrayField(TEXT("offset"), Row(Vec(Set, TEXT("offset"))));
	Take->SetArrayField(TEXT("eye"), Row(Eye));
	Take->SetArrayField(TEXT("aim"), Row(Aim));
	Take->SetObjectField(TEXT("emitters"), Emitters);
	FList List;
	FBlocks Shapes(Out, TEXT("shapes.bin"));
	for (FLayer& L : Layers)
	{
		FJson O = MakeShared<FJsonObject>();
		O->SetStringField(TEXT("name"), L.Name);
		O->SetStringField(TEXT("kind"), L.Kind);
		O->SetStringField(TEXT("emitter"), L.Emitter.ToString());
		O->SetNumberField(TEXT("entry"), L.Entry);
		O->SetNumberField(TEXT("most"), L.Most);
		O->SetObjectField(TEXT("about"), L.About);
		O->SetStringField(TEXT("layout"), L.Shape.Layout);
		O->SetArrayField(TEXT("tile"), Row({ (double)L.Paint.TileW, (double)L.Paint.TileH }));
		O->SetArrayField(TEXT("paintSheet"), Row({ (double)L.PaintW, (double)L.Paint.Cols, (double)L.PerPaint }));
		O->SetArrayField(TEXT("placeSheet"), Row({ (double)(L.PlaceW / 4), (double)L.Place.Cols, (double)L.PerPlace, (double)L.Wide, (double)(L.Place.TileH / 2) }));
		O->SetNumberField(TEXT("points"), L.Shape.Points.Num());
		FList Parts;
		for (const FIntVector& P : L.Shape.Parts) Parts.Add(MakeShared<FJsonValueArray>(Row({ (double)P.X, (double)P.Y, (double)P.Z })));
		O->SetArrayField(TEXT("parts"), Parts);
		TArray<float> Rest;
		for (const FStaticMeshBuildVertex& V : L.Shape.Points) Rest.Append({ V.Position.X, V.Position.Y, V.Position.Z, V.TangentZ.X, V.TangentZ.Y, V.TangentZ.Z });
		O->SetArrayField(TEXT("index"), Shapes.Add(L.Shape.Index.GetData(), (int64)L.Shape.Index.Num() * 4));
		O->SetArrayField(TEXT("flat"), Shapes.Add(L.Shape.Flat.GetData(), (int64)L.Shape.Flat.Num() * 8));
		O->SetArrayField(TEXT("rest"), Shapes.Add(Rest.GetData(), (int64)Rest.Num() * 4));
		O->SetArrayField(TEXT("frames"), L.Frames);
		List.Add(MakeShared<FJsonValueObject>(O));
		L.PaintRT->RemoveFromRoot();
		if (L.PlaceRT) L.PlaceRT->RemoveFromRoot();
	}
	Take->SetArrayField(TEXT("layers"), List);
	Shapes.File->Close();
	Sim.File->Close();
	for (TUniquePtr<FBlocks>& F : Files) F->File->Close();
	FFileHelper::SaveStringToFile(Text(Take), *(Out / TEXT("take.json")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

	Rep->SetNumberField(TEXT("layers"), Layers.Num());
	Rep->SetNumberField(TEXT("frames"), Frames);
	Rep->SetArrayField(TEXT("materials"), Materials);
	Rep->SetArrayField(TEXT("skipped"), Skipped);
	FList Says;
	for (const FString& T : Notes) Says.Add(S(T));
	Rep->SetArrayField(TEXT("notes"), Says);
	Stage.NC->DeactivateImmediate();
	return Text(Rep);
}
