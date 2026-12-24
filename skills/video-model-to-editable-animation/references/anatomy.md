# Check leg order and ankle rotation

This page is about legs, shoes and cuffs. Whether shoulders, elbows, forearms, wrists, hips, knees, feet, waist and neck stay within a person's range is a check of its own that comes first: [human limits](human-limits.md).

Use the Blender executable for the take. Run the check on a saved copy with the motion active. It reads evaluated transforms, touches no source file and checks all armatures, including background actors. Example from a shell with Blender on PATH and the skill directory as the working directory.

```text
blender --background --factory-startup --offline-mode --disable-autoexec "scene.blend" --python-exit-code 1 -P scripts/anatomy_check.py -- --samples 2 --out "anatomy.json"
```

Mark every beat intended to read as a straight leg and pointed foot. Append a separate `--extend "Lead:R:289:289"` for each actor, side and interval using that scene's own timing. Use the armature's Cast name or object name. For fast changes and contacts, repeat over a short window with `--first 281 --last 302 --samples 8`. Use frames on both sides of a join. Inspect actual full-speed playback as well. A closing key outside the visible range can be included via `--last`.

To inspect a single pose, set `--first` and `--last` to the same frame. A one-frame report sets `motion_sampled` to false. It can measure a bent kick, crossed legs and ankle twist. Always sample the surrounding motion to check jumps, recoveries and the instant of contact.

## Read the report

- Read every actor's flags and review ranges. A zero process exit means the script ran. An unmapped rig, missing camera or skipped check still needs attention. Provide a per-rig mapping in a working copy of the helper if the default names do not apply.
- **Reversed knees.** Project the knee separation onto the character's current left–right hip axis. A sign reversal in an ordinary stride calls for review on that actor and on every offset reuse. Check the supporting foot and heel clearance. Keep the foot contact fixed, correct the knee bend plane and lateral track, and blend the correction through nearby keys. Recheck the shoe, cuff, hips, root travel, opposite leg and ground.
- **Silhouette.** The camera test finds intersecting projected centerlines. Check potential crossings in the actual shot, a front view following the pelvis and a side view. Treat a normal side-view overlap as occlusion only when the spatial order and clothing clearance agree. Prefer separate silhouettes when seen from behind. Do not turn a natural side stride into a waddle. The proximity test uses lower leg axes within 8% of leg length. Verify mesh thickness independently.
- **Automatic extension review.** Even with no marked beats, the script finds the peak of a high reach in Blender world space. The ankle must be near or above the hip, the chain at least 88% extended and the other foot lower by at least 42% of leg length relative to the hip. It asks for a look if the knee or shoe bends more than the configured tolerance there. Check intent before changing a flexed foot. Low reaches, deliberately tucked poses and airborne moves can fall outside this heuristic. Always mark intended extensions as well.
- **Ankle.** Measure foot rotation relative to the moving shin after removing the rig's rest offset. An axial twist over 55° or a change over 35° in one sample calls for inspection. At marked straight extensions, test the hip–knee–ankle and knee–ankle–toe chains. The initial review tolerance is 25° each. Check the actual shoe axis on the dressed mesh. A tail pointing up in a controller is not the toe. Use `--twist` and `--bend` to calibrate to the rest geometry and authored intent. Preserve natural ankle flexion in walking, crouches and landings.
- **Correction.** Reorient the ankle control in the shin’s moving rest frame. Inspect the pole and preserve the authored support leg, limb lengths, silhouette and timing. Check the intended contact surfaces at and between frames for missed contact, clipping and a sudden bend. Render a matched close-up before and after and check recovery at normal speed.
- **Rigid bodies.** A single R6 leg supplies its top and lower endpoint. It has no measured knee or ankle. Verify the block's true top and sole against the mesh. Account for body scale, clothing and the orientation of actual pivots.

## Check dressed lower legs

Run the second pass on the same saved scene. It discovers the visible weighted meshes for each armature and tests the left lower leg, shoe and cuff against the right at full and half frames. It uses evaluated triangles and render subdivision settings in a background process. No scene changes are saved.

```text
blender --background --factory-startup --offline-mode --disable-autoexec "scene.blend" --python-exit-code 1 -P scripts/leg_surfaces.py -- --samples 2 --out "surfaces.json"
```

1. Check the mesh list against the cast and wardrobe. Inspect `other_rigs` and `no_complete_lower_triangles`. A body may be masked under a costume. Confirm the visible outer surfaces actually ran. Include additional clothing or shoes as needed. Explicit `--mesh "Actor=Clothing object"` arguments replace automatic discovery. Repeat them with the same actor label to combine pieces. Adjust the mapping for rigid bone-parented blocks or custom rigs. Never infer geometry from an unmapped limb.
2. Check every entry in `surface_review`. `near_frame` estimates whether the triangles can enter the camera frame. It cannot see through occluders. A hit outside the frame still matters for a reused cycle, a reflection or a later camera move. Verify the surface and depth in an isolated view. A collision between cuffs can happen even if both ankle tracks have good left-right order.
3. Preserve the loaded sole and the hip trajectory. Give the airborne shoe room at the narrowest pass, guide the knee in the same direction, ease the offset over adjacent keys and inspect the original and delayed copies. Reopen and test again. Rerun short ranges with `--first`, `--last` and `--samples 4` or higher for fast motion.
4. This pass requires constant mesh topology. It tests triangles whose three vertices all have their strongest weight in the same lower limb. It reports the first overlapping pair of mesh parts per time and actor. It can miss containment, weights at seams, unweighted accessories, other body parts and contact between samples. Keep the camera, side, floor and support checks.

## Regression cases

Test a marked straight kick with a bent knee and a folded shoe. The extension check should flag it even when the saved transforms match exactly. Test two runners with the same unintended crossover at different offsets. Each should get its own flagged interval. Compare with a clean side view where the legs only overlap in projection.

Check the supporting leg again after correcting the free leg. A planted shoe can stay in the same place while the knee turns away from it. Inspect the rest-relative twist and compare both legs in motion through recovery.
