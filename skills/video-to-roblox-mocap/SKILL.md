---
name: video-to-roblox-mocap
description: Turn a video of a person moving (a YouTube link, a phone clip, or an AI-generated clip of a mannequin) into game animation on Roblox R15, Roblox R6, both, and/or Epic's UE5 mannequin, with RGB MoCap (single-camera motion capture; ExMR body-and-hands model, SAM 3.1 tracking) and keyframe-coach's polish and audit built in. Covers setting RGB MoCap up, R6 limbs whose tops act as elbows and knees (or the older 60/50 rule), fixing twitches, teleports, frame skips, foot slide and body flips, held weapons that point where the video's do (swords cutting edge first, never through the body, steady guns, magazine reloads), and clean transparent renders. Use it whenever someone wants mocap from a video, animations for Roblox or Unreal from a reference clip or dance, to retarget a capture onto R15 or R6, to put a weapon in a captured hand, or to fix a captured animation that jitters, slides or clips, even if they never say "RGB MoCap" or "mocap".
---

# Video to Roblox mocap

One video of a person in; their motion on Roblox R15 and R6 (and Epic's UE5 mannequin) out, polished, checked, and
rendered side by side with the video. Everything here was built and tuned on real takes (sword combos, a greatsword,
a rifle reload, prone, sprints, rolls, acrobatic kicks with a backflip, fifty dances), and the scripts are the exact
ones that made those results.

`SKILL_DIR` is this file's folder. The driver is `SKILL_DIR/scripts/mocap.py`; run it with a Python that has numpy,
opencv-python and Pillow (`python -P mocap.py ...`).

## Before anything: four questions

Ask these in one go (AskUserQuestion when available). Each changes what you do, and guessing wastes long runs.

1. **Which bodies?** Roblox R15, Roblox R6, both, and/or the UE5 mannequin (Manny). The pipeline makes all three
   anyway; the answer decides what to show and render.
2. **Where does the video come from?** A clip they have, a YouTube link (download it only after they say yes, with
   `yt-dlp`, and only the part they need), or an AI-generated clip (paid: say the price before generating anything).
3. **Is anything held?** A sword or blunt weapon, or a gun? Then which model (see references/weapons.md for what
   the model file needs).
4. **What is it for?** A game (they will import it), or a video (they want clean transparent renders)?

## Setup check

```
python -P SKILL_DIR/scripts/mocap.py setup
```

It reports Blender (5.x), ffmpeg, RGB MoCap and its models, keyframe-coach, and the Python packages. For anything
missing, follow references/setup.md: installing RGB MoCap from its GitHub, its body models (ExMR needs the SMPL-X and
MANO files, which the user downloads after registering on their sites), SAM 3.1 (the user accepts Meta's licence
themselves; never answer that prompt for them), and AMD cards. Settings come from the environment: `RGBMOCAP`
(RGB MoCap's folder, default `C:\RGBMoCap`) and `BLENDER` (path to blender.exe).

**Licence, say it once:** RGB MoCap's body models (ExMR, FlowHMR, SMPL/SMPL-X) are for non-commercial use, so
animations made with them are tests and personal work unless the user has a licence for commercial use.

## The workflow

All steps take `<ws>`, a workspace folder (`init` lays it out; keep it off OneDrive/Dropbox: captures and renders
are gigabytes), and `<take>`, a short name for the clip.

1. **A good clip** (references/capture.md): one continuous shot, one person, the whole body in frame the whole time,
   a steady camera, 3 to 12 seconds. Cut it with ffmpeg first: capture breaks at a camera cut. For AI video, a plain
   grey mannequin, full body, static camera, one continuous shot works best (prompt notes in references/capture.md).
2. **Workspace:** `python -P mocap.py init <ws>` copies the pipeline, installs the bundled keyframe-coach if it
   isn't installed, and builds the plain R15 and R6 rigs from numbers (`assets/rig_spec.json`).
3. **Capture:** `python -P mocap.py capture <ws> <video> <take>`. Defaults: ExMR, SAM 3.1 tracking with the prompt
   "person", static camera, flat floor, foot locks. Add `--camera moving` for a panning camera, `--model flowhmr` for
   the other model. Retries by itself when RGB MoCap's Resource Safety stops a job for memory.
4. **Bake:** `python -P mocap.py bake <ws> <take>`. Puts the take on the plain R15 and R6 (the keyer), polishes R15
   (weight shifts, a gentle spiral and overlap, every planted sole held to its spot), and works R6 out from it with the
   rule below. Its last lines say how far each top travels, how deep blocks sit in each other and that the saved file
   is what was meant: read them. `--r6 share` keeps the older 60/50 rule instead; only with that one, add
   `--lying legs` or `--lying arms` when the body tips over (rolls, flips, cartwheels, prone): `--tilt 35,60` for prone
   and acrobatics, `50,75` for a roll in a run.
5. **Mannequin:** `python -P mocap.py mannequin <ws> <take>`: RGB MoCap's own retarget onto Epic's Manny, as FBX.
6. **Figures or weapon:**
   - Unarmed: `python -P mocap.py figures <ws> <take>` (`--follow` when the person travels across the frame).
   - Holding something: `python -P mocap.py weapon <ws> <take> --weapon <model.blend> --paint <texture.png|#hex>
     --kind blade|gun --length <metres>` (details and options: references/weapons.md).
   Both write `grid.mp4` (the video, Manny, R15, R6 at 1920 x 1080), `R15.mp4`, `R6.mp4`, `Manny.mp4`, the scene
   with everything in it, and keyframe-coach's audit. `--test` renders five frames instead, to check the setup fast.
7. **Look, then check** (below). Look at a sheet of the video beside the figures at several moments (`sheet.jpg`
   beside `grid.mp4`) before trusting any number: wrong-way weapons and bodies that read differently from the video
   only show there.
8. **Clean renders for a video:** `python -P mocap.py clean <ws> <take> --rig R15 --from figures` (or `--from weapon`,
   `--from take`): one figure alone, transparent, 1080 x 1080 at 30 fps, as a VP9 WebM with alpha (checked by decoding
   it with libvpx-vp9). The look is Roblox's classic colours (yellow head and arms, blue torso, green legs).
9. **Into Roblox:** the keyed rigs export per frame; `workspace/tools/motion/combos/keyframes.luau` builds
   KeyframeSequences in Studio from a take's JSON (references/rigs-and-r6.md).

When a step fails, its own output says where; references/capture.md and references/checks.md list the failures met
so far and their fixes.

## Two capture models: pick per take

ExMR (SMPL-X with hands) and FlowHMR (body only) are both good, and neither wins everywhere. Measured on the same
clips: ExMR's wrists already point nearer a held weapon (the hand needed a median 42-degree turn against 52), and its
R6 feet slide far less; FlowHMR lies flat in a prone where ExMR propped the torso up 25 to 30 degrees. When a take
matters, capture both (`--model exmr` and `--model flowhmr` into two takes) and compare strips of the video over each
(`workspace/work/mocap/kling/strip.py`). "The best" is per take.

## The R6 rule: the tops are the elbows and knees

Roblox R6 limbs are single 1 x 2 x 1 blocks with no knee or elbow. The way to make them read as bending is to move the
**top** of the block off the shoulder or hip and let it stand where the elbow or knee would be. The bake does it from the
finished R15, joint by joint:

| In the R15 | On the R6 |
|---|---|
| a joint is only slightly bent | the limb stays straight, its top stays where it is |
| the elbow bends further | the top of the arm goes down and back |
| the elbow straightens | it goes back up, and forward past the shoulder |
| the knee bends and lifts | the top of the leg goes forward and up |
| the knees bend in a crouch | the tops go forward and the torso comes down |

It isn't done with a fixed percentage. Under 35 degrees at the elbow and 45 at the knee nothing moves. From there the
top heads for the place where it would stand in fully for the joint, and it goes further with every degree: 80% of
that way in a tight guard or a deep knee. The body rises until slightly bent legs are nearly straight under it, what
the top doesn't go back the fist or foot goes further out, and blocks that would sit in each other turn a little until
they fit. A block never copies the forearm's turn about its own line (it would spin in a fast punch), and no limb
hangs in the air beside the torso. `bake --much 0.8` sets how far the tops go (1 = all the way, 0 = not at all),
`--straight 35,45` from which bend. The older rule (legs 60%, arms 50%) is still there: `bake --r6 share`. Details,
numbers and the reasons: references/rigs-and-r6.md.

## Held weapons, in one paragraph

The weapon's direction is read from the video itself, frame by frame (RGB MoCap's SAM 3D Body keypoints for both
hands, then the blade's or barrel's line in the picture, bridged over blurred frames; where a swing is only a blur,
key the angle by hand). It is then laid in the hand. Swords roll so the edge leads every swing, and wherever the
blade would pass through the body it turns out, changing first the lean the camera can't see, easing in and out, and
last of all passes. Guns stay upright and steady. The other hand holds the hilt or handguard where the video's does.
In a reload the magazine drops and a new one comes from the pouch. Each of these was a fix to a real failure; the
failures are in references/weapons.md, so you don't repeat them.

## Checks, and the bar

The bar, in Roblox terms: no teleports, no twitches, no frame skips, no body snapping round, feet that don't slide or
float, and nothing through the body. A hand a little through a prop is fine. What runs (and how to read each number):
references/checks.md.

- **Human limits, always, before anyone sees the take:** every joint of every body in every frame against what a person
  can do (`scripts/human_limits.py`). It runs by itself after a bake, on the figures, after the weapon pass and in
  `check`; run it by hand on anything keyed or changed later: `blender -b --factory-startup "scene.blend"
  --python-exit-code 1 -P scripts/human_limits.py --`. A joint reported as BROKEN means the take isn't finished, however
  well hands, feet and blade hit their marks. How to fix one: references/human-limits.md.
- **Twitches, on anything keyed or changed by hand:** `scripts/twitch_check.py`, run the same way, finds limbs that snap
  from one pose to the next, flick aside for one frame, or whose curve runs wild between two frames where no still
  shows it. A bake keys every frame, so there it says what the capture did; `check` prints it. How to cure each:
  references/twitches.md.
- `python -P mocap.py check <ws> <take>`: the keyer's clip and jump checks (pieces through each other, teleports,
  sharp frame-to-frame jumps) and keyframe-coach's audit (foot slide, floor contact, interpolation) on every scene.
- On weapon takes, `stab-check.json` (frames with the blade or barrel inside the body, measured on the saved scene,
  not trusted from the pass's own count) and `shake-check.json` (wobble while held, and how often the edge leads a
  swing) are written by `weapon`.
- One-frame twitches (a key more than 10 degrees off the midpoint of its neighbours) are already removed by the
  polish; R15's planted feet are held; a capture's untracked stretches are listed by `capture` (`source_gaps`).

Report results plainly to the user: what was checked and passed, what wasn't checked, and what still shows (for
example "the spin at 4.6 s turns the blade 27 degrees off the video's line for four frames").

## keyframe-coach is inside

`SKILL_DIR/keyframe-coach/` is keyframe-coach (MIT, by Guilherme Mateus; its LICENSE is beside it): its audit
(`scripts/audit.py`) runs on every take, and its principles (`references/principles.md`, `engines.md`) are the
standard for any hand-keyed fix. For a fix by hand, load its guidance (`keyframe-coach/KEYFRAME-COACH.md`): block
the key poses, put limbs on arcs, offset overlap, then audit again. Never call an animation done on numbers alone:
render it and look.

## Reference files

- references/setup.md: installing and checking RGB MoCap, its models, SAM 3.1, AMD cards, Blender, ffmpeg.
- references/capture.md: getting a usable clip (YouTube, AI video prompts), the capture's options, when it fails.
- references/rigs-and-r6.md: the plain rigs, the keyer, the R6 rule and the older one, tipping bodies, Roblox export.
- references/weapons.md: the weapon model's conventions, every option of the weapon pass, what each fix fixed.
- references/human-limits.md: how far every joint goes, the poses that break most often, and how to fix one.
- references/twitches.md: snaps, flicks and wobbles between the frames: what makes them and how to cure each.
- references/checks.md: every check, its numbers, and what to do about each.
