# Checks, and what to do about each

The bar, in Roblox terms: no teleports, no twitches, no frame skips, no body snapping round, feet that don't slide or
float, nothing through the body. A hand a little through a prop is fine. Numbers are hints; always look at the
render beside the video before calling a take done, and say plainly what was checked and what wasn't.

| Check | Where | What it means | What to do |
|---|---|---|---|
| **Joints no person has** | `human-limits.json` and the `HUMAN ...` lines, by default in bake, figures, weapon and check (`scripts/human_limits.py`) | an elbow that bends backwards, a forearm wrung past its end, a thigh behind the hip: it can happen while every hand and foot is exactly where it should be | `BROKEN`: the take isn't finished; fix it from the hips outward ([human-limits.md](human-limits.md)), never by clamping the joint itself; `look at`: fine for a moment in something violent |
| Untracked stretches | `capture.json` `source_gaps` | video frames where the person wasn't tracked: the motion there is interpolated, not captured | SAM 3.1 tracking; cut the clip; or accept and say so |
| Teleports and sharp frames | `mocap.py check` (the keyer's `jump_check.py`) | a body part jumping between frames (a frame skip, a tracking flip) | find the frame in the video; a tracking flip needs SAM 3.1 or a recut; one bad frame is removed by the polish |
| Limbs that jump between two poses | how far each thigh, shin and foot turns from one frame to the next, and how far the foot goes | a step written as "on the floor", then "in the air", then "on the floor" jerks at both joins although every joint is inside its range | write each step as one smooth curve from lift to landing, with the foot's real speed at both ends; at 60 fps a fast step turns a leg 25 to 40 degrees a frame at most |
| Snaps, flicks, wobbles between the frames | the `TWITCH ...` lines of `mocap.py check` (`scripts/twitch_check.py`, on any saved scene) | a part that turns several times as far in one frame as before and after it, that is out for one frame only, or whose curve runs through a frame much faster than the steps beside it | [twitches.md](twitches.md) |
| Standing legs that are too short | distance from the hip joint to the ankle's planted spot against the leg's length, on every body | the foot can't reach the spot it stands on: it hangs in the air or is dragged. Mostly on the body with the shorter legs, where the same step is a longer one | hips nearer to that foot, or let the foot leave earlier or land later by a frame or two; never stretch the leg |
| Parts through each other | `clip_check.py` | a limb through the torso or another limb | small and brief: fine; large: look at the capture there |
| One-frame twitches | `polish-report.json` (`spikes_rot`, `worst_spike_deg`) | keys more than 10 degrees off the midpoint of their neighbours, removed | a large worst (over 90 degrees) means a flip in the capture: look at that moment |
| Root jumps | `polish-report.json` `root_jump` | the largest frame-to-frame move of the root (units a frame; Manny's in cm) | compare with the move's speed: a sprint moves fast; a standing take shouldn't |
| Body snapping round | sheets and grids | a 180-degree flip of the torso (capture confusion front/back) | recapture with SAM 3.1, or cut that stretch |
| Foot slide | `coach-audit.txt` `FOOT SLIDE ... drifts N units during contact` | how far a planted foot moves while down | R15 feet are planted by the bake; on R6, drift under about 0.3 studs in a step is the norm; large drift on a take that slides in the video (a roll, a dive) is real |
| Feet in the floor or floating | `R15-check.json`, `qa.json` `floor_error` | soles against the floor while planted (normally about a millionth of a stud) | over 0.001: the bake reported a failure; rerun it |
| R6 tops | the bake's last lines | how far each block's top leaves its joint, forward, back, down and up | in a fight arms go up to about 1.2 studs and legs 1.3, half of it or less in calm takes; near 0 everywhere: the wrong armature was read |
| R6 blocks that spin | look at a fast punch | a block turning about its own line while its arm hardly moves | the rule carries blocks along without turning; if one spins, an older `r6_follow.py` made the take |
| R6 blocks in each other | the bake's last lines | the deepest pair and how many frames are over 0.2 studs | under about 0.3 for a few frames is fine; more: look at that frame, the R15 usually has the same fault there |
| R6 feet that hang | the bake's last lines | how far a block foot is over the floor while the R15's stands | up to about 0.1 studs for a frame or two is fine; more: the leg can't reach, look whether the hips are too high for the step |
| R6 blocks turned sideways | the bake's last lines | how far a block's front is from where the R15's elbow or knee points | under 60 degrees is hardly seen; more for longer than a few frames: the shoe points sideways |
| R6 reach (only `--r6 share`) | `qa.json` `reach_limited` | frames where an R6 leg couldn't reach its spot | normally 0; many: check the rigs file (the R6 `offset` property) |
| Interpolation | `coach-audit.txt` `INTERPOLATION` | linear or constant keys | baked takes key every frame: expected |
| Weapon in the body | `stab-check.json` | frames inside the body on the saved scene, deepest in % of body height | 0, apart from a support hand on its handguard; any other: rerun the weapon pass (it runs the turn out of the body last) |
| Weapon shake | `shake-check.json` (`HELD`) | wobble while the weapon is held still | direction under about 1.5 degrees and roll under about 6 at the 95th percentile read as steady; more: the weapon pass's steadying should be on (no `--old-smoothing`) |
| Edge first | `shake-check.json` (`EDGE`) | share of swing frames where the edge leads | 80 to 95% is good; the rest are swing reversals |
| Off the video's line | `apply-report.json`, `clear-frames.json` | degrees off the video's weapon direction on screen | a median under a degree is normal; runs over 10: look at those frames, add hand keys if the video is blurred there |

## keyframe-coach's audit

`keyframe-coach/scripts/audit.py` (bundled) runs on every saved scene, R15 with `LeftFoot`/`RightFoot` and R6 with
`Left Leg`/`Right Leg` as the feet, engine `roblox`, not a loop. Each line it prints says what it measured and by how
much. It changes nothing.

## Look at the finished motion

Everything that runs after the poses (ground contact, limbs pushed out of each other, joints brought inside their range) can add a
fault of its own. A leg that turned 32 degrees a frame at most as posed jumped 113 in one frame after the step that keeps
block legs apart. So measure and look at what is saved, not at what was posed. And when such a step has to move something far, the
pose is what's wrong: there one leg stepped across the other. Pose that step again, the way a person walks it, and the
clean-up has next to nothing left to do.

## Seeing it

- `sheet.jpg` beside each `grid.mp4`: the video beside Manny, R15 and R6 at several moments. Look at it first.
- `workspace/work/mocap/kling/strip.py <video> <weapon dir> <out.jpg> <video frame>...`: a strip of chosen video
  frames over the same frames on the rigs (for a fast spin, a magazine change, a doubtful moment).
- `shake_check.py` and `stab_check.py` run on any saved scene: `blender -b <scene> -P <script> -- [--grip-at ...]`.
