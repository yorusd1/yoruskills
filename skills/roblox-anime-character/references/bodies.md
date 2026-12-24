# The two bodies, the two rigs

All sizes in studs. In Blender: one unit is one stud, Z up, the character looks to -Y, his own left is +X. The origin is the middle of the root part, the soles stand at z -3.

## R15, the block body

| Part | Middle (x, y, z) | Size (wide, deep, high) | Hangs on the joint | at |
|---|---|---|---|---|
| Head | 0, 0, 1.586 | 1.159, 1.161, 1.182 | Neck | 0, 0, 1.049 |
| UpperTorso | 0, 0, 0.200 | 1.943, 1.004, 1.698 | Waist | 0, 0, -0.600 |
| LowerTorso | 0, 0, -0.800 | 1.991, 1.004, 0.401 | Root | 0, 0, -1.000 |
| UpperArm | 1.5, 0, 0.369 | 1.001, 1.002, 1.242 | Shoulder | 1.0, 0, 0.790 |
| LowerArm | 1.5, 0, -0.224 | 1.001, 1.002, 1.118 | Elbow | 1.5, 0, 0.014 |
| Hand | 1.5, 0, -0.850 | 0.984, 1.028, 0.316 | Wrist | 1.5, 0, -0.756 |
| UpperLeg | 0.5, 0, -1.421 | 0.993, 0.973, 1.363 | Hip | 0.5, 0, -1.000 |
| LowerLeg | 0.5, 0, -2.201 | 0.993, 0.973, 1.301 | Knee | 0.5, 0, -1.870 |
| Foot | 0.5, 0, -2.850 | 1.009, 1.001, 0.312 | Ankle | 0.5, 0, -2.797 |

(Left side; the right side mirrors x.) Neighbours overlap on purpose: their rounded ends slide through each other when a joint bends. Leave that overlap in, or a knee opens a slit.

## R6

Torso 2 x 1 x 2 in the middle of everything, each arm and leg 1 x 1 x 2, the same head. Shoulders at (1, 0, 0.5), hips at (1, 0, -1), neck at (0, 0, 1). Six joints, no elbow, no knee, no waist. What that changes:

- Every garment piece belongs to one of six parts: a sleeve, its cuff and the hand are one piece `Left Arm__...`; trousers and shoe are `Left Leg__...`; jacket, belt and everything at the waist are `Torso__...`.
- A coat's skirt can't follow a knee. Keep it short or split it in front and behind, and let the half that touches a leg ride on that leg.
- Fewer places that can break, so more of the character has to come from the silhouette: hair, collar, cuffs, shoes.
- Say to the person that this route has been prepared but no full character was finished on it yet.

## Blocky

Roblox's own block with a small rounding on its edges. Take it for anyone who wears loose or thick clothes: coat, hoodie, armour, robe. There are no muscles to help you, so the clothes do all the work.

- **The block stays a block, the cloth is what is round.** Arms, legs, chest and hips keep flat faces and square shoulders. Rolled hems, soft folds where cloth gathers and smooth shading make him look dressed. A body that is rounded off "so it looks nicer" no longer fits the game.
- **Slimmer than you think.** Depth only at chosen places. What twelve finished ones stood off: collar 0.10, hem and buckle 0.08, belt and cuff 0.045, lapel and strap 0.03, chest plate 0.09, shoulder plate 0.14, the toe of a shoe 0.10 forward. Everything together 0.035 or less on average; in plain clothes three quarters of the surface and more lie within 0.03.
- **The head is wide and low.** Eyes stand a little further apart than in the drawing and the chin is short. Keep the angles of brow and eye, give up the lengths.
- **A helmet, a visor, a mask** sits over a finished head with a face under it, so it can come off.

## Muscular

The same block. Same joints, same bounds, same block hands. The muscles are raised out of its skin, so every animation still fits. Take it when chest, belly, back or arms are bare, or the shirt is tight.

What makes it read as trained and still as Roblox:

- **From the front**: a broad chest in two flat plates, a clear line under them, shoulders as caps that overlap the arm, a waist cut in by a few hundredths. Not a V like a comic hero: the hip block stays as wide as it is.
- **Belly**: six fields, not twelve. The upper two pairs are clear, the lowest is one calm plane. The grooves are wide and shallow, 0.02 to 0.04 deep: a narrow, deep groove looks like a cut.
- **Back**: shoulder blades, the big back muscle running down to the waist, one groove for the spine.
- **Arms**: one form for the upper arm in front and one behind, one long swell on the forearm outside. The hand stays a block.
- **Depth**: 0.03 to 0.10 for the big forms. Look at him with one light from the side: planes, no lumps.
- The chest is plain, like a toy figure's. Nothing below the belt line: he always wears trousers.

To change the muscles, move the skin that is there (push the points along their normals with a soft falloff, the same on both sides). Never stick separate lumps on: they show as sausages at the first turn. Afterwards bend him: shoulder up, elbow full, kick. Neighbouring parts must still meet.

## Slimmer, broader, a woman, a child, a giant

Only as far as the block lets you. The joints and the block's bounds stay, or animations stop fitting. Change what lies on it: a narrower waist by a few hundredths, a longer coat, bigger or smaller hair, a longer jacket for a smaller figure. Real scaling is Roblox's job, with the character's own scale values, after the import.

## Check the body before you dress it

- `views.py --mode clay` beside `layout.png`: same outline.
- `views.py --pose all --holes`: no hole at any joint.
- Every part has its Roblox name, spelled exactly.
