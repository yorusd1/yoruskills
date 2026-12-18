# Yoru Skills

A collection of Codex skills for building game assets in Blender and ZBrush and creating visual effects in Unreal Engine. The collection pairs modeling workflows with Yoru’s UV-guided texturing skill.

## Choose a workflow

| Asset | Start with |
| --- | --- |
| A character or creature from a reference | [Blender image to 3D](skills/blender-image-to-3d/SKILL.md), [Model characters](skills/model-characters/SKILL.md), or [ZBrush character and creature](skills/scenario-zbrush-character-creature/SKILL.md) |
| A modular level or building kit | [Environment artist](skills/environment-artist/SKILL.md) |
| A car, van, or truck | [Vehicle](skills/vehicle/SKILL.md) |
| A reference-matched prop | [Reference modeling](skills/reference-modeling/SKILL.md) and [Game asset modeling](skills/game-asset-modeling/SKILL.md) |
| Component proportions for buildings, household objects, and vehicles | [Capybala object anatomy](skills/capybala-object-anatomy/SKILL.md) |
| A tree with game-ready foliage | [Low-poly tree generation](skills/lowpoly-tree-generation/SKILL.md) |
| Painted and physically based surfaces | [UV-guided texturing](skills/uv-guided-texturing/SKILL.md) |
| Animation from a video (a clip, a YouTube link or an AI-generated one) on Roblox R15 and R6 or the UE5 mannequin, with held weapons | [Video to Roblox mocap](skills/video-to-roblox-mocap/SKILL.md), which includes keyframe-coach |
| Stylized effects from concept art | [Stylized Niagara VFX](skills/stylized-niagara-vfx/SKILL.md) for Unreal Engine, with an [offline motion comparison viewer](skills/stylized-niagara-vfx/references/review.md) |
| A finished Niagara effect in Roblox Studio | [Niagara to Roblox](skills/niagara-to-roblox/SKILL.md) records each layer, rebuilds it with meshes and sprites, and compares both versions from matching cameras. |

## Installation

Each folder under [skills](skills) is an individual skill. In Codex, ask the skill installer to install a folder from this repository. For example, ask it to install `skills/vehicle` from `yorusd1/yoruskills`. A newly installed skill is available on the next turn.

If you already have a customized skill of the same name, compare your local copy before updating it. Tool and software requirements are documented in the individual skills.

## Try Stylized Niagara VFX

Ask Codex to install `skills/stylized-niagara-vfx` from `yorusd1/yoruskills`. Attach your concept art, or tell Codex which image tool to use. Then describe one effect and how it should move.

> Use $stylized-niagara-vfx to build a ring of wind that skips across water twice. Mark both splash points first. Show me the result from the side and from behind the player.

The optional [overlay tool](skills/stylized-niagara-vfx/references/review.md) needs Python 3, NumPy and OpenCV with video and WebP support. Its generated HTML contains the art and video frames you supply. Keep the review private unless you have permission to share those assets.

## Try Niagara to Roblox

Ask Codex to install `skills/niagara-to-roblox` from `yorusd1/yoruskills`. Open a blank test place in Roblox Studio and give Codex the path to your Unreal project.

> Use $niagara-to-roblox to list the Niagara systems in my project. Let me choose one. Show me a local Studio preview, compare it with Unreal from the same two cameras, and stop before uploading anything.

The [setup and walkthrough](skills/niagara-to-roblox/SKILL.md) cover Windows, Unreal Engine 5.8, Visual Studio C++ tools, Python dependencies and Studio. The kit replays a recorded take. See the [limitations](skills/niagara-to-roblox/references/limits.md) for effects that depend on the camera or live game state.

## Attribution

See [Licensing](LICENSE.md) and [Sources and licenses](SOURCES.md) for the upstream notices, pinned revisions, and local adaptations. Individual licenses apply to their respective folders. The tree generation kit includes its own noncommercial terms and an exception permitting commercial use of generated outputs.
