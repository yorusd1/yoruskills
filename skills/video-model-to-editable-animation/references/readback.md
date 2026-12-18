# Check a saved Blender Action

Use a trusted scene and run these commands from the skill folder. Replace `blender` with your Blender executable and `Lead` with the armature object's exact name. Use an absolute path to the saved scene if it is in another folder. The scene checks run in Blender's Python with NumPy. The plate and timing checks use standard Python 3.

## Match playback

1. On a working copy, assign the intended Action to the armature. Set the scene rate, visible range and shot camera. Preserve the bindings and constraints needed for playback. Save a new file. If a rig requires drivers that are disabled, report the difference before trusting the result.
2. Reopen the file with automatic script execution disabled. For a single take use the following command.

```text
blender --background --factory-startup --offline-mode --disable-autoexec "take.blend" --python-exit-code 1 -P scripts/reopen_action.py -- --rig Lead --samples 4
```

For an in-place loop playing frames 1 through 24, key the matching pose at 25 and leave the playback end at 24. Add `--loop` to sample through 25. For a traveling loop, omit this switch and compare the join after removing the intended travel. For every held interval, add `--armed` and follow [the marker setup](weapons.md).

3. Read the JSON after `OVERLAY_CHECK` and the exit code. Confirm the scene hash, rig, Action, frame range, rate and sample count. Inspect peak angular and translation steps in playback. Null fields denote checks that did not run. The script rejects invalid transforms, a motionless take, a broken requested loop, registered grip failures and mismatches against supplied reference matrices.
4. Compare the rendered camera overlay and side view. Run the [leg and clothing checks](anatomy.md) for the whole cast, plus [timing checks](continuity-check.md) for the exported performance.

## Optional numerical comparison

Before saving, record the intended world transform of each evaluated pose bone as `object.matrix_world @ pose_bone.matrix`. Store the rows in a NumPy archive under `mat` with shape `(frames, bones, 4, 4)`. Include the extra closing pose for `--loop`. Append `--compare intended.npz --bones Torso "Left Leg" "Right Leg"` for a three-bone comparison on a rig with those names. Match the bone order exactly. A subset limits the transform checks to those bones.

For subframes, add `sweep` with the same bone order and `(frames - 1) * samples + 1` time samples. Check that `sweep_difference` is populated. A denser reference must align exactly with the chosen grid. The comparison tolerance is 0.00001 per matrix element. Keep the reference independent of the reopened file.

## Optional Keyframe Coach review

The [YoruSkills copy of Keyframe Coach](https://github.com/yorusd1/yoruskills/tree/main/skills/video-to-roblox-mocap/keyframe-coach) lives in the separate mocap folder. Read its guide if installed. Use its `scripts/audit.py` on the reopened active Action with the actual engine and foot names. On R6 use the two rigid leg names and independently inspect their lower ends. Record any skipped audit and keep the Blender checks above.
