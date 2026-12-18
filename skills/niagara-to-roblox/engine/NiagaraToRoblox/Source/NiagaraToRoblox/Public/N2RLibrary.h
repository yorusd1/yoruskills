// niagara-to-roblox: takes a Niagara system apart so it can be rebuilt, layer by layer, in Roblox Studio.
#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "N2RLibrary.generated.h"

class UNiagaraSystem;

UCLASS()
class UN2RLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()
public:
	/** What a system is made of, as JSON: its emitters, their renderers, meshes, materials and settings, and what can't be taken over. */
	UFUNCTION(BlueprintCallable, Category = "Niagara to Roblox")
	static FString Describe(UNiagaraSystem* System);

	/** Lets the system run unseen and writes down what every particle carried, frame by frame, and what draws it: when each layer lives and how
	 *  large the effect gets. Writes <out>/trace.json and particles.bin. Returns a JSON report. */
	UFUNCTION(BlueprintCallable, Category = "Niagara to Roblox")
	static FString Trace(UNiagaraSystem* System, const FString& SettingsPath);

	/** Films the system as it is (a copy of it, made repeatable), one moment after another, from a camera of its own for each picture:
	 *  the truth the Roblox rebuild is compared with. Raw linear half floats, <out>/film.f16. Returns a JSON report. */
	UFUNCTION(BlueprintCallable, Category = "Niagara to Roblox")
	static FString Film(UNiagaraSystem* System, const FString& SettingsPath);

	/** Takes the system apart (a copy of it): for every layer and every frame, where each point of its mesh really is, and what each
	 *  particle's surface looks like, laid out flat, colour and cover. Writes <out>/take.json and its .bin files. Returns a JSON report. */
	UFUNCTION(BlueprintCallable, Category = "Niagara to Roblox")
	static FString Bake(UNiagaraSystem* System, const FString& SettingsPath);
};
