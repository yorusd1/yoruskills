# video-to-roblox-mocap

A Claude skill that turns a video of a person moving into game animation on **Roblox R15**, **Roblox R6** (both
from one capture) and **Epic's UE5 mannequin**, with [RGB MoCap](https://github.com/toyxyz/toyxyz_RGBMocap)
(single-camera motion capture) and [keyframe-coach](keyframe-coach/) built in.

- **Capture** with RGB MoCap's ExMR (body and hands) or FlowHMR, with SAM 3.1 tracking that holds a person through
  flips and blur.
- **Retarget** onto plain R15 and R6 rigs (built from numbers, no third-party meshes), with the R15 polished and its
  planted feet held, and R6 worked out from it so that **the tops of its arms and legs act as elbows and knees**: down
  and back when an elbow bends, up and forward when it straightens, forward and up when a knee lifts, forward in a crouch
  while the torso comes down. A slightly bent limb stays straight, and no block spins or hangs in the air. The older rule
  (tops slide 60% and 50% of the way) is there to choose.
- **Hold a weapon** that points where the video's does, frame by frame. Swords cut edge first and never pass through
  the body; guns stay upright and steady; the other hand holds the handle where the video's does; reloads drop the
  magazine and load a new one.
- **Check** every joint of every body in every frame against what a person can do, by default; then teleports, frame
  skips, twitches, foot slide, the floor, and weapons in the body or shaking.
- **Render** grids beside the source video, and clean transparent WebMs in Roblox's classic colours.

Start with [SKILL.md](SKILL.md); the driver is `scripts/mocap.py`.

```
python -P scripts/mocap.py setup
python -P scripts/mocap.py init D:\mocap-ws
python -P scripts/mocap.py capture D:\mocap-ws clip.mp4 my-move
python -P scripts/mocap.py bake D:\mocap-ws my-move
python -P scripts/mocap.py figures D:\mocap-ws my-move
```

## Needs

Windows, Blender 5.x, RGB MoCap with its models, ffmpeg with libvpx-vp9, Python 3 with numpy, opencv-python and
Pillow. An NVIDIA card, or an AMD card with `scripts/rgbmocap_amd.py` (RX 7000 series). See
[references/setup.md](references/setup.md).

## Licences

- This skill's own files: the owner of this repository's choice.
- [keyframe-coach](keyframe-coach/), bundled: MIT, by Guilherme Mateus; its licence is in `keyframe-coach/LICENSE`.
- RGB MoCap is not bundled; it is installed from its own repository under its own licence.
- RGB MoCap's body models (ExMR, FlowHMR, SMPL, SMPL-X, MANO) are for **non-commercial use**: animations made with
  them are for tests and personal work unless you hold a licence for commercial use.
- See [THIRD_PARTY.md](THIRD_PARTY.md).
