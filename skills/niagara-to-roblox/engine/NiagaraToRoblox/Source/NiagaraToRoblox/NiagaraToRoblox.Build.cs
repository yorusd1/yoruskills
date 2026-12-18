using UnrealBuildTool;

public class NiagaraToRoblox : ModuleRules
{
	public NiagaraToRoblox(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine" });
		PrivateDependencyModuleNames.AddRange(new string[] { "Json", "RenderCore", "RHI", "UnrealEd", "Niagara", "NiagaraCore",
			"MeshDescription", "StaticMeshDescription", "MeshUtilitiesCommon" });
	}
}
