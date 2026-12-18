# How it works, and why

Read this before changing a script, or when a result is wrong in a way `fixes.md` doesn't list. Every number here was measured, not assumed; where a number was only tried on one version, it says so.

## 1. The take, inside Unreal

The plugin (`engine/NiagaraToRoblox`, C++, editor only) never touches the asset. It duplicates the system in memory, makes it repeatable (one seed, fixed time steps), and runs it in a scene of its own that nobody sees. Three jobs:

**Trace.** Runs the system through a Niagara sim cache and writes what every particle carried, frame by frame, and what draws each emitter. `look` reads when each layer is alive and how far it reaches from this.

**Film.** Renders the system as it is, one picture for each camera shot, as raw linear half floats. This is the truth everything is compared with. A shot is `[tick, eye x y z, target x y z, field of view]`; ticks never go back, and repeating a tick holds the moment, which is how the camera can circle a frozen frame.

**Bake.** For every mesh or sprite renderer it adds two stand-ins that wear the layer's own materials, compiled again with a different last step:

- a **paint sheet**: each particle's surface laid out flat by its own UVs, side by side, far away from the effect. It is rendered twice, over black and over white, which gives the light the surface sends and how much it hides. Because the real material runs, whatever it does is in the picture: panning textures, erosion, masks, colour over life, fresnel.
- a **place sheet** (meshes only): the same layout, but each point writes where it really is in the world after the material has moved it. That is how a flat strip that a material bends into a ring, or a mesh whose points are pushed by noise, comes out as its true shape.

Two things had to be found out the hard way and are worth knowing:

- Unreal's front faces are counter-clockwise on screen. A flat sheet shows every triangle from one side only, so each triangle is turned to face the sheet's camera; otherwise a material that paints its back differently (`TwoSidedSign`, as Unreal's own default sprite material does) comes out at its back's 15 %.
- A flat sheet has no view direction of its own, so anything that asks for one (fresnel, camera vectors) gets the direction from the review camera to the real point. It is right for that camera and close for others.

What can't be recorded this way is listed in `limits.md`; the plugin writes a note on each layer it applies to.

## 2. The kit

`build.py` reads the bake and writes `play.json` with the meshes and pictures it names.

**Mesh layers** become real meshes, one set for each frame, in Roblox's own mesh format (`rbxmesh.py`). Only triangles whose picture shows anything are kept, which is most of the saving: a layer that is mostly cut away costs little. A mesh holds at most 19,900 triangles (Roblox's limit is 20,000), so a fine layer is several. Each mesh wears its own rectangle of a page. A picture larger than a page goes out in blocks.

**Sprite layers** become cards, because a card is what a sprite is:

| Niagara | Roblox |
|---|---|
| faces the camera | a `BillboardGui` |
| lies along a direction (velocity or custom) and turns round it to the camera | a `SurfaceGui` on a thin part that the player turns each frame |
| keeps a direction of its own (custom facing) | a small two-sided mesh |

Niagara's sprite axes, as the engine computes them: facing the camera, right is the view's right and the picture's down is the view's down. Aligned, right is the cross of the direction to the camera with the alignment, and the picture's down runs against the alignment. Rotation turns clockwise on screen. The pivot moves the middle by size times (0.5 minus pivot), and the camera offset moves it toward the eye. Unreal's space is left-handed and Roblox's right-handed, so every cross product changes sign on the way: in Roblox, right is `up:Cross(toEye)`.

Pictures that are another one only dimmer, thinner or tinted are kept once: a card's colour and transparency multiply its picture (measured below), so a burst of a hundred sprites that fade is usually one picture.

**Axes and size.** Unreal's centimetres (x ahead, y right, z up) become studs (x right, y up, -z ahead): the same shape, not mirrored. A metre is 3.5714 studs unless `--scale` says otherwise, because a stud is 28 cm.

## 3. Light: making Studio show what Unreal showed

Unreal adds light up in linear light and shows the sum through a film curve. Studio is different in two ways, both measured in Studio in December 2026:

- **It blends in the square root of light.** Laying one see-through picture over another mixes their roots, not their light.
- **It has a curve of its own**, `scripts/studio_tone.json`: what Studio shows for each grey texel of an unlit surface.

So `look.py` takes each surface's linear light, finds what Unreal would show for it, and looks up the texel Studio shows as that same value. White in a kit's picture stands for a light of 2.56, not 1, so that an effect's hottest parts are over a game's bloom threshold as they were in Unreal.

**A surface that is only its own light.** Roblox has no unlit material for a mesh with a see-through picture. This is one: a black `MeshPart` with a `SurfaceAppearance` whose colour map is the picture, whose emissive, metalness and roughness maps are white, `AlphaMode` Transparency, `EmissiveStrength` 256 and `Color` (k, k, k) with k the root of (2.56 / 256). A fully rough black metal reflects nothing, so no lamp, sun or sky changes it, and what is left is `(texel / 255)² × k² × 256`.

**Cards**, measured on twelve squares with a ratio of 0.99 to 1.00: the root of a card's light is `texel × ImageColor3 × alpha × (1 - ImageTransparency) × √Brightness`, the same for a `BillboardGui` and a `SurfaceGui`, with `LightInfluence` 0. With `Brightness` 2.56 a card and a surface show the same.

**Soft edges.** A see-through surface on a part with `Transparency` 0 is broken up into dots. At 0.02 it blends smoothly, like a card. Solid layers (opaque and masked materials) stay at 0 and are cut at half cover.

**Additive layers.** Roblox has no additive blending for a surface. What is behind a see-through surface isn't known when the kit is built, so each picture is solved to come out right over black and over something pale, and close in between (`Look.card`). Where many bright additive layers lie over each other, Studio comes out a little darker than Unreal: that is the largest difference left in the effects tried.

**Bloom.** Neither film has any. Unreal's bloom is the project's post-processing, not the effect, so the plugin films without it. Roblox is the surprise: a place with no enabled `BloomEffect` still gets a bloom of Roblox's own on every light over 2 (a disabled one counts as none). Only a `BloomEffect` with `Intensity` 0 switches it off, and the stage adds one while it films. Cards are drawn after the bloom and never glow.

**A place's own exposure.** The player divides a place's `Lighting.ExposureCompensation` back out, so an effect looks the same in a place that uses it.

## 4. The comparison

`film` and `grab` use the same shots. In Studio, `Stage.luau` puts the place's lighting aside, builds a black room, sets the camera from each shot, and draws each moment's number as tiny squares in the picture's corner; `studio.py` films the window itself (not the screen, so other windows don't matter), reads the number, and saves each moment the second time it is drawn, because the first can still be half the moment before. `compare.py` then measures only where either picture shows something, since black everywhere else says nothing:

- how far apart the pixels are on average, of 255;
- what share of them is more than 24 apart;
- likeness (SSIM, 1 is the same picture).

Edges are the last thing to get right. Unreal's capture has no edge smoothing, Studio's view has, and Studio sharpens by a pixel. So `film` draws each picture twice as large each way and brings it down (`--smooth`), weighing hot pixels down first as a renderer does. What is left on an effect of thin lines and one-pixel sparks is still a few of 255, which is why the picture has to be opened.

A moment that is black in both films is left out of the numbers: two black pictures are a perfect match and say nothing. `compare` warns when many moments are black, which usually means the camera misses the effect.

**How large each picture is.** A mesh's own size says little about what its material makes of it: a strip a few metres long can become a ring of stones forty metres round, and a quad half a metre wide a chip of ten centimetres. So `bake` first takes a quick measure (every few frames, tiny pictures) and reads, from where each triangle's corners really end up, how many centimetres the layer's picture covers across and down. Each layer then gets about one texel for every pixel the review camera sees of it at its distance. On the first effect this was tried on, the default before that gave a ring of stones texels sixteen centimetres long and small chips texels a twentieth of a centimetre.

**Where the review camera stands.** A mesh's own box says little once its material has moved its points (a flat strip bent into a ring is nowhere near its box). So `look` films the effect from three sides and from above, takes everything all four cameras see as the effect, and stands the review cameras so that it stays whole in the picture through the full turn.

## 5. What it was tried on

- Unreal's own `SimpleExplosion` template (two sprite layers and 80 translucent mesh particles): 118 frames, 6.3 of 255 apart on the still camera and 6.5 on the full turn, likeness 0.89 and 0.88. What is left is edge smoothing, one-pixel sparks, and the bright middle where additive puffs overlap.
- A stylized effect of eleven mesh layers, 42 frames, whose materials bend strips into rings of stones and turn thin sparks to the camera: 5.5 of 255 apart on the still camera, likeness 0.92 (7.8 and 0.85 before each picture was sized by what the camera sees, which also halved the kit from 132 pages to 66). On the full turn 10.0 apart and 0.80 over all: 4 to 6 apart and 0.88 to 0.95 once the main shapes are up, up to 40 apart in the first moments, which are only those camera-turned sparks seen from the side.
- The first run of `SimpleExplosion` was 34 apart: every sprite was four to six times too dark. The comparison caught it, the cause was the front-face rule above, and it is fixed in the plugin. That is the tool working as meant.
- Windows 11, Unreal 5.8, Roblox Studio 0.751. Other engine versions build the same source but were not run.
