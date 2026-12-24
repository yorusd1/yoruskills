---
name: video-model-to-editable-animation
description: Turn selected footage, an image-to-video reference or key frames drawn by an image model into editable Blender Actions using a rig overlay. Use for realistic characters and Roblox R15 or R6, including joint overlays, planted feet, leg crossings, weapon grips, strike contact, full dashes, airborne combos and loop checks.
---

# Transfer a filmed performance to an editable action

Use the video as a reference for authoring poses. A ring track, a motion estimate and a rendered preview alone cannot substitute for a saved editable action. Keep captured motion imports out of an overlay-only assignment. Work one performance at a time, with the original armature, costume, proportions, neutral transforms and attachment artwork. Preserve originals and earlier trials.

The input is a dressed rig and either a chosen clip or an approved plan to create a reference. Author the Action in Blender. The included scripts check your work. For a review of an existing Action, start with [the saved scene](references/readback.md) and the relevant checks below. Keep the original scene unchanged.

## Start from a video model

When the user needs a new source, follow [the plate, quote and selection procedure](references/source-video.md). Render a neutral costumed input with color-coded landmarks and matching camera data. Run the [plate checker](scripts/check_plate.py), visually inspect it and get the provider-specific cost approved before submitting a paid run. Save the original return and receipt. Only transfer selected takes. If the user already chose footage, go directly to shot registration and keep the work local unless requested otherwise.

## Start from an image model

When there is no footage and the move is new, an image model can draw its key poses on one sheet, on your own body with joint points. Follow [key frames from an image model](references/source-pictures.md): about twelve poses a move from the sheet, their timing from studied footage and everything between them keyed by hand. Never let the model draw the in-betweens.

## Establish the shot

1. Confirm the chosen take, actor, frame range, source digest, camera, fps, target rate and intended root travel. Keep the owner's latest explicit overrides separate from the selection export. Keep a table that maps each output frame to the corresponding source frame and its contact or motion cues.
2. Decode through the last exposure. Establish the frame clock before sampling. Keep camera cuts, lead-in, holds and any retiming in a correspondence table. For a loop, keep closing pose N+1 outside the N displayed frames. A repeated key inside playback can cause a skip.
3. Use the original input plate and actual rest geometry to recover projection. Match aspect, crop, scale, perspective and the planted plane. One camera transforms the entire actor for a frame. Preserve a second fixed side view to reveal depth, leaning and floating. If the camera follows, separate camera translation from body travel.

## Fit the dressed body

- Mark changes of weight, support, direction and gaze before filling intervals. At each exposure follow visible landmarks, colored lines and garment edges. Check both directions across occlusions. Reject a cuff that jumps to a hip ring, or a foot that switches sides. Mark uncertain observations as partial or inferred and exclude unsupported observations from measured accuracy.
- Read [rig-specific decisions](references/rigs.md) for the target. Set root, hips and chest before distal motion. Carry depth through the sequence using repeated poses, silhouette changes, perspective, joint limits and contacts. Preserve limb lengths. Keep any inference separate from the projected evidence.
- At each exposure project the costumed rig into the source. Show the unmodified image, a translucent full-body overlay with visible contours, the evaluated joint lines and a dressed side view. Trace the actual contact surface. Refine the largest visible differences first. Prefer a small interval correction with eased boundaries over another whole-clip fit. Recheck its neighbors and repeat.
- Retain editable control paths and named Actions. Keep consistent quaternion signs before interpolation. Use editable poles or keyed local rotations to handle hidden limbs. Key densely where the timing demands it. Preserve the dense original while simplifying any export copy. Recheck its source frames and fractional frames.

## Keep every handheld weapon fixed

For any weapon, lock the handle to the center of the hand’s front face in **position and rotation** throughout each hold. On R6 use the hand region at the end of the arm and let the weapon turn about that spot (see [R6](references/rigs.md)). Seat the usable grip midpoint in the fist. Register one constant hand-to-weapon transform, applied after blending. Move the arm and hand together with the weapon to aim or clear the body. Never key a separate swivel or slide inside the hand. For a carried sword keep the point forward and the cutting edge down.

Follow [weapon fitting and checks](references/weapons.md) from the first pose. Register every held interval and both contacts on a two-handed grip. On the reopened action run the [grip check](scripts/grip_check.py) through the readback helper with `--armed`, including subframes, transitions and loop closure. Inspect the actual hand and handle in close-up. A missing check, shifting handle or change of grip angle during a hold blocks approval. Correct and retest every affected reuse.

## Preserve the entire movement

Before fitting attacks, chained moves or locomotion, mark the load, support changes, contacts, flight, landing and recovery on the approved reference. Follow [combat and motion continuity](references/combat.md). Mark where an input can be buffered separately from where a new action can safely replace the old one. Keep the full running phase of a dash. Confirm every intended strike on the displayed geometry before adding trails or impact effects.

Check the reopened Action, each blend and the final playback or edit against the same plan. Run [the continuity checker](scripts/check_continuity.py) with [the trace format](references/continuity-check.md). Track cadence and support, plus elbow, wrist and blade motion where applicable. Resolve jumps, freezes, chatter and missing beats. A clean source clip can still be cut short by the player or camera edit. Verify both direct input and any guided sequence.

## Check anatomy before delivery

Hold every joint of every body in every frame against [what a person can do](references/human-limits.md), by default and before anyone sees the first preview. Run [human_limits.py](scripts/human_limits.py) on the reopened scene: `blender -b --factory-startup "scene.blend" --python-exit-code 1 -P scripts/human_limits.py --`. A hand or blade can hit every mark on an arm that is broken, and the same fault then twists every other body made from it. BROKEN means the take is not finished. Correct the pose from the hips outward, never by clamping the joint that was reported.

Run [twitch_check.py](scripts/twitch_check.py) on the same reopened scene, the same way: `blender -b --factory-startup "scene.blend" --python-exit-code 1 -P scripts/twitch_check.py --`. A limb can stay inside every range and still snap between two poses, flick aside for one frame, or run so steeply through a frame that motion blur doubles it. The last one shows on no frame, only in the film. [What it finds and how to cure it](references/twitches.md).

Run [the anatomy check](references/anatomy.md) with [anatomy_check.py](scripts/anatomy_check.py) on the reopened animation. Include the whole cast, every retimed reuse and the frames between keys. Run the automatic high-reach screen even without markers. Also mark intended straight extensions explicitly. Follow the supporting ankle and knee through recovery, even if the sole stays still. Inspect the shoe, shin and knee alignment, ankle twist, leg order, near intersections and the camera silhouette. On R6 use the real block ends. Separate projection overlap from a physical crossover. Resolve unintended crossings and folded feet, then repeat the check and compare front, side and final-camera playback. Record unresolved findings before calling a take ready.

Run [the surface check](scripts/leg_surfaces.py) on the dressed cast too. Even when both knees stay in order, a shoe can still pass through a trouser cuff. Follow the mesh instructions in [the anatomy notes](references/anatomy.md). Cover off-camera phases of reusable motion as well as the shot. Correct the free limb while preserving the supporting patch. Recheck the whole interval on every shifted copy.

## Verify the saved version

1. Save to a new file. Reopen in background Blender with auto-execution disabled. Sample the evaluated rig and camera, including subframes and the actual loop seam. Compare with the intended world transforms and screen projection. The [readback helper](scripts/reopen_action.py) checks transforms, loop closure and registered weapon grips. Follow [the Blender commands and sample setup](references/readback.md).
2. If available, run Keyframe Coach on the **reopened active Action**, selecting the target engine, feet and loop type. Save its output. Resolve each warning against footage and geometry. Where a proxy leg slides during a heel roll, measure the low shoe surface over the same stance. If Coach is unavailable, document that gap. Never count a skipped check as a pass.
3. For in-place loops restore designed travel before measuring sole drift. Measure the same supporting material while planted and change the patch at a visible roll. Distinguish free foot movement near ground from loaded contact. Check head, raised sleeve, waist, costume intersections, held art continuity and floor clearance between keys. Run comparisons at the actual rate and in slow motion. Inspect both joins and any abrupt velocity reversal. Label the limits of each proxy measurement.
4. Keep reference errors, saved-file differences, playback results and the visual assessment separate. A small matrix error only proves that the file reproduced the intended keys. Use the owner's quality threshold. Correct poor intervals and test again before updating a review index. Deliver the editable scene, a clean loop or take, overlays, evidence and remaining limitations. Distinguish Blender playback from engine testing.
