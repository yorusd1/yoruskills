# Into Roblox

## Import

`export.py` writes one FBX and one GLB with every piece where it belongs, in studs.

1. Open a place with a plain R15 (or R6) block rig: Avatar tab, Rig Builder, Block Avatar.
2. Import the FBX with the 3D Importer (Home tab, Import 3D). One mesh a piece, scale 1 stud, no merging. The pictures come with it, or upload `face_calm`, `face_blink` and the sheet as images.
3. Run `attach_to_rig.luau` in the command bar with the imported model and the rig selected. It hangs every piece on the body part before the `__` in its name, turns collisions and weight off, and hides the rig's own parts that are covered.
4. Play an animation. Walk, run, jump, a punch, a kick.

If a piece sits in the wrong place, its body part is wrong in its name, not its position.

**Limits**: 5,000 triangles for a blocky character and 10,000 for a muscular one, everything counted. `export.py` takes the number from the body the file was started with (`--budget` for another) and writes nothing over 10,000; Roblox itself refuses a mesh over 20,000.

**Pictures**: Roblox takes textures up to 4096 and sends each device the size it can use, 1024 on small phones ([texture specifications](https://create.roblox.com/docs/art/modeling/texture-specifications)); a picture sent up as a plain Decal may still arrive at 1024. A 1024 sheet looks fine from a few studs away and takes a quarter of the memory of a 2048 one, so 1024 for a game full of players, 2048 for a hero in close-ups. The rule doesn't change: look at it in Studio at the game's distance.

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
5. The picture at 1024, or 512, and look from the game's normal distance.

The number to hold: 5,000 triangles in all for a blocky character that other players see, 10,000 for a muscular one, less when a match has very many of them. Nothing over that goes into a game; keep the full copy for pictures and films. Measure on a phone; most of Roblox plays there.

## On the player's own head

When the character is an outfit that players put on, they keep their own head and hands. Try it that way before you call it finished: the rig's own block head under the hair and the hat, from all sides. Hair that was fitted to a narrower head of your own lets theirs come through at the temples and at the nape. `references/hair.md` says how far it has to stand off.

## Moderation

Uploads go under the person's account and get reviewed by strict machines. A full, clean red can be taken for blood. It is measured when a picture goes onto the model (hue within 14 degrees of red, saturation over 0.62, not dark): wine and brick cloth easily lands a little over that. `--calm-reds 1` on `sheet.py take` and `face.py lay` holds it just under, and nobody sees the difference; a red that has to stay bright (glowing eyes) is better a small piece of its own with a plain colour, not paint. This line is our own, a careful one, not a rule Roblox wrote down.

Before every upload look at each picture at double size: nothing red that could be blood, no bones or skulls, no crosses, no letters you didn't plan, no outline that could be misread. Bare chests are plain. Neutral file names. Ask the person before each upload.
