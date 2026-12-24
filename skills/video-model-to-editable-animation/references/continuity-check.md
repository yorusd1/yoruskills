# Check motion continuity

Mark required beats, contact windows and cadence on the approved source first. Sample the **reopened, blended output** at a fixed rate including the joins and between keys. Record the source frame actually played at each output tick. Keep the plan independent of this readback so a cut cannot erase its own evidence.

From the skill directory run `python -B scripts/check_continuity.py trace.json`. This tiny synthetic trace illustrates the format. Use the real source timing for each shot.

```json
{
  "hz": 60,
  "phases": [
    {"action":"flip","frames":[1,4],"flight":[1,3,3]},
    {"action":"knee","frames":[1,2]}
  ],
  "watch": {"tip":{"kind":"point","max_speed":30}},
  "samples": [
    {"tick":0,"action":"flip","frame":1,"grounded":false,"tip":[0,0,1]},
    {"tick":1,"action":"flip","frame":2,"grounded":false,"tip":[0,0,1.2]},
    {"tick":2,"action":"flip","frame":3,"grounded":true,"tip":[0,0,1.4]},
    {"tick":3,"action":"flip","frame":4,"grounded":true,"tip":[0,0,1.5]},
    {"tick":4,"action":"knee","frame":1,"tip":[0,0,1.6]},
    {"tick":5,"action":"knee","frame":2,"tip":[0,0,1.8]}
  ]
}
```

- `tick` counts consecutive integer output samples. Each distinct action run needs a phase, including pauses. Give adjoining beats different labels even when from one take. `frames` spans required inclusive source frames. Extra lead and tail are allowed. Set phase `max_step` to the largest intended source-frame increment per tick (default 1). Use equal endpoints for an intentional hold.
- `flight` gives the first required airborne frame and earliest and latest acceptable landing. Measure boolean `grounded` from the evaluated support surface against the floor. Keep a grounded recovery after landing through the required end. For a flip into a knee, include the kick, descent, plant and weight catch before transitioning. Split additional jumps into their own phases.
- For a run, add e.g. `"stride":{"frames":[10,70],"changes":[8,18,28,38,48,58],"tolerance":2,"min_distance":12}` inside its phase. Each stride sample needs a world `root` XYZ and signed `lead` such as left minus right foot position along travel. `changes` are expected lead-swap tick offsets from the first stride sample. Tolerance defaults to one tick. Optional `deadband` ignores near-zero sign noise. Use planar root positions to measure horizontal distance. Omit the distance floor for in-place cycles. Two consecutive moving intervals with repeated lead or repeated source frame flag a potential freeze. Limit this check to active steps.
- `watch` is optional. Include each watched field on every sample, in consistent coordinates. Use XYZ `point` values for elbow, wrist, blade base and tip, or scalar `degrees` for a signed joint angle. Supply `max_speed`, `reversal_step` or both. Set speed ceilings from the approved motion in units or degrees per second. Without a ceiling, peaks are reported for comparison only. Angle steps use the shortest arc. Sample fast enough to resolve turns.

- Add `"reversal_step":0.02` to a watched field to review opposing adjacent steps that both exceed that distance in scene units per sample, or degrees per sample for an angle. Choose a threshold from the approved motion, measurement noise and sample rate. The example is for the local 60 Hz hand study. A one-tick shake can stay below the speed ceiling. Check arm and tip paths in a common frame and again relative to the root. For a weapon present only during a hold, run a separate trace spanning that interval.

The JSON report lists `errors`, speed peaks and reversals needing `review`, phase measurements and `peak_speeds`. Exit 0 means no flags for supplied checks, 1 means inspect flags, and 2 means invalid input. Inspect flagged ticks with their neighbors at speed and in slow motion. Preserve verified impact peaks and document them. Recheck after repair. A clean trace cannot certify contact, direction, smoothness or motion hidden between samples. For snaps, flicks and what a curve does between two frames run [twitch_check.py](twitches.md) on the saved scene: it needs no plan and no trace.

Run `python -B -m unittest discover -s tests -p test_continuity.py` for regression cases.
