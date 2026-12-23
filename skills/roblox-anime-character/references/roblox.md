# Into Roblox

## Import

`export.py` writes one FBX and one GLB with every piece where it belongs, in studs.

1. Open a place with a plain R15 (or R6) block rig: Avatar tab, Rig Builder, Block Avatar.
2. Import the FBX with the 3D Importer (Home tab, Import 3D). One mesh a piece, scale 1 stud, no merging. The pictures come with it, or upload `face_calm`, `face_blink` and the sheet as images.
3. Run `attach_to_rig.luau` in the command bar with the imported model and the rig selected. It hangs every piece on the body part before the `__` in its name, turns collisions and weight off, and hides the rig's own parts that are covered.
4. Play an animation. Walk, run, jump, a punch, a kick.

If a piece sits in the wrong place, its body part is wrong in its name, not its position.

**Limits**: 10,000 triangles for the whole character is this skill's maximum: `export.py` writes nothing heavier (`--budget 5000` for a lighter one, a good aim for a blocky figure); Roblox itself refuses a mesh over 20,000. Textures up to 1024 in most places; larger pictures come in smaller. A 1024 sheet looks fine from a few studs away; for close-ups split the character on two sheets (body and clothes, hair).

**This is a character for the person's own game**: an NPC, a skin, a start character. Selling it as an avatar bundle in Roblox's shop has other rules: one mesh a body part, about 10,700 triangles in all, cages for layered clothing, set attachments, a moderation review and a fee. Say that before someone counts on it.

## The matte look

Cel paint must not shine. A MeshPart that wears its picture through `TextureID` keeps a plastic gleam at grazing angles, whatever its material says. Two ways:

- **SurfaceAppearance** on the mesh: `ColorMap` the sheet, `RoughnessMap` a plain white picture (white is fully rough), no metalness. Matte from every side. It has to be made in Studio's Edit mode; a running game can't write those pictures.
- **Material Fabric** with `Reflectance` 0 and the picture in `TextureID`: quicker, nearly as matte.

Then the light: anime tones die under a hard yellow sun. Soft shadows, ambient light around a third to a half, exposure 0, little or no bloom. Judge the character in the light of the game it goes into, not in an empty place.

## R6

The same steps with six parts and Motor6Ds. Use a stock R6 block rig. The left arm is called `Left Arm`, with a space, and so are the pieces. Classic animations fit as they are.

## Movement

Any R15 animation fits, because joints and part names are Roblox's own. For moves of his own: `keyframe-coach` (by hand, in Blender) or `video-to-roblox-mocap` (from a video).

Things that hang (coat, sash, long hair) are stiff here: each piece moves with one part. For a slow walk that is enough. For life, turn those pieces a few degrees late, against the movement, with a small script; or keep the character's moves short and sharp, where stiffness reads as style.

## The blink

`blink.luau`: a LocalScript in StarterPlayerScripts or in the character. It swaps the head's picture between the two uploads. Load both first (`ContentProvider:PreloadAsync`), or the first blink is a grey flash.

## A lighter one for many players

Work on a copy. In this order, looking after each step:

1. Delete what nobody sees: insides, faces under other cloth, the scalp under thick hair.
2. Fewer steps along each lock and round each tube.
3. Join pieces that move with the same body part into one mesh (`export.py --join`): fewer meshes help more than fewer triangles.
4. Small hair locks out, big ones stay: keep the silhouette.
5. The picture at 1024, then 512, and look from the game's normal distance.

The number to hold: 10,000 triangles in all for a character other players see, 4,000 to 5,000 when a match has many of them. Nothing over that goes into a game; keep the full copy for pictures and films. Measure on a phone; most of Roblox plays there.

## Moderation

Uploads go under the person's account and get reviewed by strict machines. Before every upload look at each picture at double size: nothing red that could be blood, no bones or skulls, no crosses, no letters you didn't plan, no outline that could be misread. Bare chests are plain. Neutral file names. Ask the person before each upload.
