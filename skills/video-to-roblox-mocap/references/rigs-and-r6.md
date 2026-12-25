# The rigs, the keyer, the R6 rule, and into Roblox

## The plain rigs

`init` builds `<ws>/art/motion/2026-12-01-parkour/plain-rigs.blend` from `assets/rig_spec.json` with
`scripts/make_rigs.py`: numbers only (each bone's rest matrix and rotation mode, each part's box and how it hangs on
its armature, the floor, the keyer's three cameras, and two custom properties), so nothing in it comes from another
model. The parts are plain rounded boxes.

- **R15:** 15 parts on 16 bones (HumanoidRootPart, LowerTorso, UpperTorso, Head, and upper, lower and hand or foot
  for each limb), facing -Y in Blender (Roblox -Z), 5.2 units tall, 1 unit = 1 Roblox stud. Roblox (x, y, z) is
  Blender (-x, z, y).
- **R6:** 7 bones, standing 4.5 units to +X, with the same 15 parts bound to its 6 limbs. The bake swaps its limbs
  for Roblox's own square 1 x 2 x 1 blocks.
- **The custom properties matter.** `R6["offset"] = (4.5, 0, 0)` tells the keyer where R6's bones stand off R15's;
  without it the keyer assumes 0.7 and puts the whole R6 2 to 5 studs off (found while rebuilding the rigs). Each part
  carries `"R15 segment"`, the R15 piece it stands for.

Rebuilt this way, the unarmed combo's final take came out with every R15 joint within 0.001 studs of the original and
the R6 limbs identical; only the parts' own shapes differ (plain boxes).

## The keyer and the bake

`bake` runs, in the workspace:

1. `tools/motion/combos/rgbmocap.py` (the keyer's driver): `bvh_in.py` reads the BVH (turns it to face -Y, finds the
   floor and the hips, plants running steps from RGB MoCap's contacts), then `rgbmocap_keys.py` adds the take to
   `combos.py`'s keyer as a combo, with one added pass, the swing lift (a foot swinging between two holds clears the
   floor by an arc). The keyer keys R15 and derives R6 from it, with its clip and jump checks. Out:
   `<ws>/art/motion/2026-12-01-rgbmocap/<id>/<id>.blend` and `<id>.json` (every frame of both rigs).
2. `work/mocap/kling/bake_cine.py`:
   - R15 polish (`work/mocap/final_pass/polish15.py`): weight shifts from the swing and the step, a gentle spiral
     through the spine, overlap on the trailing side; it first runs the R6 pass (`work/mocap/r6_polish/polish.py`:
     captured leg targets, the hip leading, a delayed head).
   - R15's soles held to their spots wherever RGB MoCap says a foot is down, solved up the leg without scaling.
     Checked: `R15-check.json` (plant and floor error, normally around a millionth of a stud).
   - The older R6 (`work/block6050/bake.py`, legs 60%, arms 50%). Checked: `qa.json`.
   Out: `<ws>/out/Kling-cinematic/<take>/<Name> - R6 L60 A50.blend`.
3. `work/r6_follow/r6_follow.py`, unless you ask for `--r6 share`: works R6 out again from the finished R15 with the rule
   below and saves `<Name> - R6 follow.blend` beside it, with both R6 actions inside. Every later step takes this file.

These scripts patch each other by text (that is how they were built and approved), so change them only knowing that:
a line one of them searches for must stay as it is.

## The R6 rule: tops as elbows and knees

An R6 limb is one stiff block, so everything that reads as "bending" comes from where its **top** goes.

| In the R15 | On the R6 |
|---|---|
| a joint is only slightly bent | the limb stays straight and its top stays at the joint |
| the elbow bends further | the top of the arm goes down and back |
| the elbow straightens | it goes back up, and forward past the shoulder |
| the knee bends and lifts | the top of the leg goes forward and up |
| the knees bend in a crouch | the tops go forward and the torso comes down |

`work/r6_follow/r6_follow.py`, limb by limb and frame by frame:

1. **A slight bend stays straight.** Up to 35 degrees at the elbow and 45 at the knee the block lies along the line from
   shoulder to hand, or from hip to sole, and its top doesn't move (`--straight 35,45`). A figure whose tops slide on every
   small bend looks loose, as if its limbs were hanging on strings.
2. **A deeper bend moves the top**, a little more with every degree. Its goal is the place where it would stand in fully for
   the joint: hold the far end at the R15's hand or sole, lay the block along the forearm or shin, and a block of 2 studs
   reaches past the elbow or knee by itself. At 110 degrees of elbow and 115 of knee it has gone 80% of that way
   (`--much 0.8`; 1 = all of it, 0 = nothing moves).
3. **The far end makes up for the rest.** What the top doesn't go back, the fist or foot goes further out, at most 0.55 studs.
   Punches and kicks reach further that way, which suits a body with such short limbs. A straight arm reaches on past the
   R15's hand by `--over 0.35`. A sole that stands on the floor stays exactly where the R15's is. With both hands on one
   weapon add `--both-hands`, so that the two grips keep their distance.
4. **The body rises** until slightly bent legs are nearly straight under it. In a real crouch it still comes down.
5. **A block doesn't turn about its own line.** The R15's forearm turns with the elbow. A block that copies that spins while
   the arm hardly moves, up to 29 degrees a frame in a fast swing. So it is carried along with the limb's direction instead,
   and comes only slowly to where its sides stand upright. A leg's block follows the foot while that stands on the floor.
6. **Blocks part.** Where two sit in each other, the limb turns a little about its own hand or sole, smoothly over
   neighbouring frames: an arm by 48 degrees at most, a leg by 16. No corner goes under the floor. Where a hand sits in a
   lifted thigh the whole arm rises first (0.45 studs at most): turning would flip its top up like a wing.
7. **No limb hangs in the air.** Gaps wider than 0.08 studs between a limb's block and the torso are closed; a trace can come back when blocks part.
8. **Every standing foot is on the floor.** On its toes the R15's heel is up, and a block that ends at the middle of that sole hangs.
   The block goes straight down until its lowest corner touches, lets go as the foot rises, and keeps its top within 0.17 studs
   of the torso (`--hip-gap`). Where the leg is still too short the body sinks, 0.25 studs at most.
9. **A block's front points where the R15's knee or elbow points.** A bare block looks the same after a quarter turn, a block
   with a shoe or a sleeve on it doesn't. Look at it on a dressed body, or paint one side of the block.

**Why not a fixed percentage.** The older rule sends an arm's top 50% of the way to the elbow and a leg's 60% to the knee,
whatever the bend. The top is there already at 20 degrees, so a guard moves it no further than a slightly bent arm: too much
where it should be calm, too little where it should bend. More percent is worse: at 80 to 100 the block aims from the elbow
with twice a forearm's length, and the hand flies up to a stud past the R15's.

Measured over six hand-keyed fights (1,964 frames: fists, kicks, a rifle, a sword), in studs:

| how far a block's top is from its joint, middle value, by the R15's bend | 0 to 35 degrees | 35 to 60 | 60 to 90 | 90 to 180 | most |
|---|---|---|---|---|---|
| arm, 60/50 | 0.44 | 0.41 | 0.40 | 0.47 | 0.62 |
| arm, this rule | 0.35 (forward: it reaches) | 0.14 | 0.40 | 0.91 | 1.25 |
| leg, 60/50 | 0.78 | 0.51 | 0.67 | 0.90 | 1.89 |
| leg, this rule | 0.18 | 0.18 | 0.35 | 0.95 | 1.34 |

The old rule moves an arm's top by the same 0.4 to 0.5 whatever the elbow does. This one keeps it still while the elbow is
nearly straight and moves it twice as far when the arm folds. A block turns about its own line by at most 10 degrees a frame
(the old rule: 29), and at most 0.15 studs of air stay between a limb and the torso (the old rule: 0.64). The body stands up
to 0.9 studs higher than with the old rule.

Read the lines the bake prints last and look at a side view. If a move looks stiff raise `--much`, if its limbs look loose
lower it or raise `--straight`. A block deep in another one usually means the R15 has the same fault at that frame: fix it
there.

It also runs alone, on any scene with an R15 and an R6 built like the plain rigs:

```
blender -b "my-move.blend" --python-exit-code 1 -P r6_follow.py -- "my-move - R6 follow.blend" [--much 0.8] [--straight 35,45]
```

## The older rule (legs 60%, arms 50%), still there to choose

`bake --r6 share` leaves the take as `work/block6050/bake.py` makes it:

- Limbs are Roblox's own square 1 x 2 x 1 blocks (measured off its shipped R6 mannequin:
  `work/block-limb-test/measurement.json`), never rounded. The new rule uses the same blocks.
- Each leg's top moves 60% of the way from the hip toward the R15 knee, each arm's top 50% from the shoulder toward the R15
  elbow, and the block then aims at the R15 ankle or wrist.
- An arm's top leaves its shoulder by about half a stud and is there already at 20 degrees of bend, so a tight guard moves
  it no further than a slight bend. That is why it looks stiff in a fight. It is calm and never looks torn, which suits
  walks, dances and talking.
- Verified per take in `qa.json`: torso, top, contact and floor errors (around a millionth of a stud), contact samples, and
  `reach_limited` (frames where a leg couldn't reach its spot: normally 0).

## Bodies that tip over (only for the older rule)

The new rule reads every limb from the R15 in whatever way the body lies, so it needs nothing here. With `--r6 share`:

The slide and the floor-locked feet assume a standing body. Lying down (prone, a dive, a roll, a cartwheel, a flip),
they pull the blocks off the hips. `bake --lying legs|arms --tilt t0,t1` runs `r6_lying_fix.py`: wherever the torso
tips past t0 degrees (fully by t1), each limb blends to plain R6, its top on the torso's joint, aimed at the R15
ankle or wrist. Upright frames are untouched; the original is kept as `... - before lying fix.blend`.
Used: prone and acrobatics `--lying arms --tilt 35,60`; a run with a roll `--lying arms --tilt 50,75`.

## Into Roblox

- `<id>.json` (from the keyer) holds every frame of both rigs; the final scenes hold the polished keys.
- `tools/motion/combos/keyframes.luau` builds KeyframeSequences in Studio from such a take, for an R15 or R6 rig (it
  reads both Motor6Ds and AnimationConstraints); its header says how to run it through a Studio connection.
- An R6 weapon needs a Motor6D grip; a reload's hand-off needs a second grip on the other hand.
