# Lock a weapon to the hand

Use this for every handheld weapon, either hand, every body and every transfer or reuse. Preserve the original unarmed take. Treat a grip as a rigid attachment for the entire time the hand holds the weapon.

## Fit once on the dressed rig

1. Find the center of the actual gripping face in rest geometry. On R6 use the hand area at the end of the rigid arm's front face. On R15 use the front of the hand. For a realistic fist use the corresponding palm contact, including the visible glove. Measure the width across that hand in scene units. Check local axes on each rig and each hand separately.
2. Seat the middle of the usable grip in the hand. A long shaft can have a designated grip area for each hand. Keep enough handle in contact to read as a grasp. Verify in close front and profile views that the handle meets the face, the guard clears the fingers and the fingers wrap the usable grip. Keep the tip, cutting edge and barrel clear of the hand.
3. Place a rigid contact marker on the hand at the center of the front face. Place a second marker on the actual weapon handle at the matching contact point. Match their **full orientation** once, including roll. For a grip that passes through the fist this second point is where it exits the hand, distinct from the grip midpoint inside the hand. Use right-handed orthogonal frames. Attach each marker to its own geometry or the bone driving that geometry. Never drive both markers from the hand or animate a marker to conceal a mismatch.
4. Calibrate the weapon's working direction separately. For the sword carry, point the blade forward with the cutting edge down. For an axe, hammer, spear, staff, bow or other weapon, fit its own grip and working direction. The front face defines the contact. The type of weapon determines the shaft direction.

## Keep the attachment fixed

For a sword, register two more points on the visible blade at the guard and tip, plus an edge witness opposite the spine. Verify edge orientation throughout drawn intervals. Check the [swept cut, follow-through and trail](combat.md) independently of the handle test. A stable grip can still carry a blade past the target on the wrong side.

Let H be the final hand world transform, F the front marker in hand space and G the matching contact marker in weapon space. With column vectors, compute the constant hand-to-weapon offset once and apply it after posing, constraints and blending.

```text
offset = F @ inverse(G)
weapon_world = H @ offset
```

A fixed joint, bone parent or rigid constraint can implement the same relation. Preserve it through moving roots, armed idles, walking, running, attacks, rolls, turns, transitions, retiming, exports and loop seams. Drive aim, edge direction, recoil and clearance through the wrist, arm and torso. On R6 move and turn the entire block with a traveling shoulder. Give the armed arm its own swing if the free swing points the weapon the wrong way. Never counter-rotate the weapon inside the hand to keep it level.

For two hands, drive the weapon from the primary hand and solve the support arm to a second fixed grip. Check both contacts independently. For dual wielding, bind each weapon to its own hand. End the hold only at an intentional release, throw, handoff or regrip. Keep world motion continuous across changes of parent. Register a new hold on contact. Never split a continuous hold to hide drift.

## Give the free hand a job

An empty hand in the air makes a one-handed blade look unfinished. If the blade has a scabbard, let the free hand hold it at the hip from the first frame to the last, ready to sheathe:

- **Hold.** The scabbard goes through the belt at the hip of the free hand, its tail back, a little outward and down (about 20 and 25 degrees). The hand closes just under the mouth, forearm from behind, elbow out. Attach the scabbard to that hand as rigidly as the blade to the other.
- **Every cut.** The hand draws the scabbard back along its own line by 5 to 12 cm, so that scabbard, shoulders and blade make one line. During the draw itself it is about 20 cm, with the edge turned outward so that the blade leaves level.
- **Sheathing.** Lay the back of the blade on the scabbard hand near the guard. Draw the blade out forward to the sword side until its tip falls into the mouth. Then bring it home along one line: quick at first, slow for the last hand's width, then a stop. Eyes stay ahead.
- **Blade and scabbard share one curve.** While the blade is inside, move it only along that arc: a turn about the arc's center, never a straight slide.
- **The hand may turn round the scabbard** while the blade goes in, up to about 60 degrees. A scabbard is a tube. Without that turn the wrist goes past its end. This is the one exception to the fixed hold: key the turn, and keep the hand's place along the scabbard.
- **Check** the scabbard against thigh, hip and floor in every low stance, and the drawn blade against the hand while it slides in.

## Verify every hold on the reopened action

Use [reopen_action.py](../scripts/reopen_action.py) with [grip_check.py](../scripts/grip_check.py). On the editable copy, save a JSON string in the active Blender Action's custom property `weapon_grips`. The readback helper automatically checks the saved rows. Pass `--armed` on every equipped action so missing registrations fail. Each row contains the two object names, hand width in world units, and the inclusive first and last held frames. For example, a two-handed hammer loop displayed on 1–24 with closure at 25 could use these measured markers and widths.

```python
import json
action = rig.animation_data.action
action["weapon_grips"] = json.dumps([
    ["HandFront.R", "HammerGrip.R", 0.20, 1, 25],
    ["HandFront.L", "HammerGrip.L", 0.19, 1, 25]
])
```

For an existing scene with markers, repeat `--grip` for each contact or interval instead of editing the source. From the skill folder, this checks a single continuous hold on the example loop.

```text
blender --background --factory-startup --offline-mode --disable-autoexec "carry.blend" --python-exit-code 1 -P scripts/reopen_action.py -- --rig Lead --armed --loop --samples 8 --grip HandFront.R HammerGrip.R 0.20 1 25
```

Include both loop endpoints when held through closure. If the same pair is held on the first and last displayed frames, the loop check also covers the repeated closing pose. Omit `--loop` for a one-shot. Match the sample grid to the actual contact boundaries. Check at least the intervening half frames, with denser sampling through fast moves and blends. If using a different engine or rig adapter, pass independently evaluated marker matrices to `grip_check.inspect(hand, grip, frames, width)` as two NumPy arrays shaped `(N,4,4)`, increasing sample times and the measured width. Sample actual playback after all constraints. Never synthesize the observed weapon from the expected offset for this test.

Read `OVERLAY_CHECK.weapon_grips` and the process exit code. Missing coverage or a null report on an armed action is unchecked. Compare reported holds with the shot list. A gap above 0.1% of hand width or a relative rotation above 0.1° fails, including twists about a stationary grip. These allowances cover numerical noise. Correct the rig or arm motion and rerun the affected take and its reuses. A marker pass alone cannot establish the fit. Check the actual wrap, grip coverage, wrist, costume, other hand, blade or head direction, floor and body clearance on moving close-ups and at normal speed. Repeat in the target player after export when available and label any untested stage.
