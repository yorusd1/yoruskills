# Block R15 geometry and painted materials

## Measure the reference

Use a fresh classic **Block Avatar R15** at the intended scale. An empty `HumanoidDescription` can have different body and proportion defaults. The approved block reference explicitly used `BodyTypeScale = 0`, `ProportionScale = 0`, and height, width, depth and head scales of 1. These values choose this particular body preset. Other R15 bodies have different proportions. [Studio Rig Generator](https://create.roblox.com/docs/studio/rig-builder) · [HumanoidDescription scale properties](https://create.roblox.com/docs/reference/engine/classes/HumanoidDescription)

The [capture module](../scripts/capture_block_r15.luau) returns a serializable table for the 15 named parts plus HumanoidRootPart. It measures dimensions, meshes, sockets, rest transforms, joint offsets and the height of the root above the soles. It obtains a temporary unparented model and cleans it up on success or failure.

1. In a **scratch Studio place**, create a ModuleScript named `CaptureBlockR15` in ServerStorage. Paste the contents of the capture module into it.
2. In the Studio Command Bar, run the code below. It selects a StringValue containing the result. A tool that can receive Luau return values can instead call the capture function and return the JSON directly to its file writer.

   ```lua
   local capture = require(game.ServerStorage.CaptureBlockR15)
   local result = capture()
   local value = Instance.new("StringValue")
   value.Name = "ClassicBlockReferenceJSON"
   value.Value = game:GetService("HttpService"):JSONEncode(result)
   value.Parent = game.ServerStorage
   game:GetService("Selection"):Set({value})
   ```

3. Copy `Value` to `block-reference.json`, or save the selected StringValue to a local **XML** model named `block-reference.rbxmx`. This Python command extracts its JSON into the current directory.

   ```sh
   python -c "import json,pathlib,xml.etree.ElementTree as E; s=next(n.text for n in E.parse('block-reference.rbxmx').iter('string') if n.get('name')=='Value'); pathlib.Path('block-reference.json').write_text(json.dumps(json.loads(s),indent=2),encoding='utf-8')"
   ```

If the generation service is unavailable and a fresh, unposed stock block rig is already in Studio, pass that model to `capture(model)`. The helper records the supplied rig as its source and leaves it in place. Use its documented reference origin and recorded scale to distinguish it from a custom body.

Coordinates use studs, +Y up and −Z forward. Every CFrame is a twelve-number array containing X, Y and Z followed by the 3×3 rotation in row-major order. `parts[name].root_cf` is relative to HumanoidRootPart. `floor_cf` uses the same axes with the lowest foot bounding-box corner at Y=0. Joint `c0` is local to the parent and `c1` to the child. At rest, `parent.CFrame * c0` coincides with `child.CFrame * c1`. The helper reads Motor6Ds and AnimationConstraints and can recover a rest joint from paired stock RigAttachments. It rejects a posed reference with noncoincident bind frames.

Keep geometry and joints in a single basis throughout assembly. The original glTF working convention was +Y up, +Z forward, with native positions mapped to `(-x, y, -z)`. Apply the same change of basis to rotations and directions, and the inverse when writing into Studio. A uniformly translated or rotated reference rig must give the same floor-relative measurements.

## Fit the visible body and outfit

- Use the measured stock limb mesh geometry. Align its local mesh bounds and orientation with the live MeshPart size and rest frame. Elbows and knees have complementary curved ends with **overlapping bounding boxes**. Replacing both ends with full rectangular solids at those bounds causes clipping.
- Match sleeves, straps and seams over the full standing anatomical chain against the four body design views. Place those landmarks on the final UV islands for both segments at each articulation. This keeps an elbow-height band continuous in motion and preserves left/right asymmetry.
- Include the actual top, underside and internal joint-cap UVs in the paint guides. Check the mapped shoulder from above and bend the elbow to verify that the exposed cap continues the neighboring cloth or skin. Pad each island with its local color for filtering. [Final body and clothing atlas workflow](paint-and-head-briefs.md#paint-the-final-body-and-clothes)
- Model a collar, cuff, belt or lapel only where the painted feature actually wraps or changes the silhouette. Trace its boundaries onto the curved supporting body surface. Build an inner and outer profile with thickness, shape folds and taper gradually, bevel hard rims, and paint the raised piece from the same palette and seams. When refitting existing garments, project outward along support rays from the old body to the new one and retain the original signed clearance. Inspect the interior as well as the visible border. Trim buried/coplanar faces and confirm seams during a bend.
- Keep the supplied head and hair's proportions. Fit using the chin/neck contact and eye line. Hair tips and cap height belong to the design and should not determine body scale. Recess any scalp-covering panels under the surrounding locks. Match skin values across cheek, jaw, chest and arms in the actual Studio light.
- Keep each visible section bound to the segment supporting it. In Blender this rigid build assigned each vertex a weight of 1 to its owning bone. In Studio the release used stock-named driver parts and 15 Motor6Ds with measured C0/C1 frames, plus independent textured MeshParts welded with `C0 = driver.CFrame:ToObjectSpace(visual.CFrame)` and identity C1. This retains custom UVs when Studio would composite the paint on the named humanoid parts. Keep rendered pieces massless and non-colliding when drivers own collision. A sash tail attached to its knot should follow the knot's driver.

## Apply the matte finish

These settings apply to the base-color-only matte treatment. For a requested mixed or layered outfit, follow the material-specific finish and target bindings in step 5 of the main wardrobe skill.

Split the visual diagnosis into two tests. Orbit the Studio camera around a stationary character, then inspect the unlit albedo from several angles. A highlight shifting with the camera comes from the shader. A silver streak visible in the unlit color image is baked into the artwork. Soften only streaks that look wet or metallic, protecting facial features, pupils, hems and deliberate anime value breaks.

| Target | Settings used for the approved finish |
| --- | --- |
| Roblox Studio | On each **visible character MeshPart**, use `Enum.Material.Fabric`, `Reflectance = 0`, a neutral white base tint and its existing painted TextureID/TextureContent. Remove a conflicting SurfaceAppearance when intentionally replacing that shader. Hidden drivers, scenery and UI are outside this pass. |
| Blender | Principled BSDF with painted sRGB albedo, roughness 1, metallic 0, specular IOR level 0, IOR 1, and zero coat, sheen, transmission and emission. Clear shader-input texture links that would override those values. Preserve authored alpha where needed. |
| Portable glTF | Embed the albedo in the GLB. Use roughness 1, metallic 0, `KHR_materials_specular.specularFactor = 0` and `KHR_materials_ior.ior = 1`. Remove conflicting glossy channels in the target material. Reopen the export with a renderer supporting these extensions. |

In the local wardrobe, switching from SmoothPlastic to Fabric kept the native paint visible and suppressed the moving highlights. Assigning local color, roughness and metalness URIs to a SurfaceAppearance produced gray meshes despite successful individual preloads. For the local-asset method, a successful preload must be followed by a visible color check. A project using hosted Roblox texture maps can validate its own PBR configuration separately. [Roblox PBR texture maps](https://create.roblox.com/docs/art/modeling/surface-appearance)

For a packed, metallic/roughness GLB, the [matte GLB helper](../scripts/matte_glb.py) writes the same geometry, UVs, albedo and rig into a new file with diffuse material settings. It applies to every material in the input, so use the character asset on its own. Run from the skill folder:

```text
python scripts/matte_glb.py character.glb character-matte.glb
```

## Verify and hand off

1. Compare the visible bare body with the stock reference at the same scale, feet aligned. In this unit-scale block preset the waist pivot sits near 2.40 studs above the floor, the neck at 4.00 and each upper arm is 1.00 wide. Check all segment sizes and joint frames from the fresh capture. Restore hair and clothing for a second comparison.
2. Reopen the saved Studio place. Check front, side and three-quarter views at rest, in a stride and with a deep elbow/knee bend. Inspect joints, sleeve ends, belts and free tails for floating, clipping or coplanar flicker. Check pairwise clothing/body and clothing/clothing intersections at rest and inspect the moved pieces in pose. Shallow overlap between stock articulated limb ends is intentional.
3. Compare the same camera, pose and light before and after the matte change, then repeat at a second camera angle. Check a dark lock, a shoulder corner and a cloth fold or cap. Measure an unchanged patch of skin and a saturated garment color to catch a desaturated or gray fallback. Save a full-character proof and relevant crops.
4. Pack paint into the editable Blender and character GLBs. In the native .rbxlx/.rbxmx bundle, include the exact mesh and texture dependencies referenced by each asset. The project used local `rbxasset://textures/<pack>/…` files and a local Studio installer. Supply that installer and its files when handing this layout to another workstation. For a game intended to run on Roblox, use authorized Roblox asset IDs and verify on a client that has no local working-copy assets. Keep that publishing step separate from local preview.
