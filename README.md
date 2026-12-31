# Yoru Skills

A collection of Codex skills for building game assets in Blender and ZBrush and creating visual effects in Unreal Engine. It also covers interactive game interfaces and sound effects. The collection pairs modeling workflows with Yoru’s UV-guided texturing skill.

## Choose a workflow

| Asset | Start with |
| --- | --- |
| Game sound effects and layered audio for footage | [Yoru Game SFX](skills/yoru-game-sfx/SKILL.md) covers reference listening, original takes, voting and live gameplay checks. |
| Game menus, HUDs and animated titles | [Yoru Game GUI](skills/yoru-game-gui/SKILL.md) covers concept art, editable layers and live controls. Try the three looks and three motion styles in the offline lab. |
| An original anime character for Roblox, from a picture or an idea | [Roblox anime character](skills/roblox-anime-character/SKILL.md) goes from concept art to a rigged R15 character in nine steps. Tested so far on one full blocky R15 character. See its [honest limits](skills/roblox-anime-character/README.md#honest-limits). |
| Clothes and heads for blocky Roblox characters | [Roblox anime wardrobe](skills/roblox-anime-wardrobe/SKILL.md) |
| Cleaner keyframe animation for a game | [Keyframe Coach](skills/keyframe-coach/SKILL.md) by Guilherme Mateus |
| A character or creature from a reference | [Blender image to 3D](skills/blender-image-to-3d/SKILL.md), [Model characters](skills/model-characters/SKILL.md), or [ZBrush character and creature](skills/scenario-zbrush-character-creature/SKILL.md) |
| A modular level or building kit | [Environment artist](skills/environment-artist/SKILL.md) |
| A car, van, or truck | [Vehicle](skills/vehicle/SKILL.md) |
| A reference-matched prop | [Reference modeling](skills/reference-modeling/SKILL.md) and [Game asset modeling](skills/game-asset-modeling/SKILL.md) |
| Component proportions for buildings, household objects, and vehicles | [Capybala object anatomy](skills/capybala-object-anatomy/SKILL.md) |
| A tree with game-ready foliage | [Low-poly tree generation](skills/lowpoly-tree-generation/SKILL.md) |
| Painted and physically based surfaces | [UV-guided texturing](skills/uv-guided-texturing/SKILL.md) |
| A game animation from one sentence, with no mocap and no video, on Roblox R15, R6 and Unreal's mannequin | [Prompt to Animation](skills/prompt-to-animation/SKILL.md) has an image model draw twelve key poses, then poses the rig and keys the rest by hand. It also covers fights with real hits, movement sets, weapon holds and first-person swings. See its [honest limits](skills/prompt-to-animation/README.md#honest-limits). |
| Editable Blender keyframes from a video reference, a generated performance or key frames drawn by an image model, including realistic rigs and Roblox R15 and R6 | [Video to Editable Animation](skills/video-model-to-editable-animation/SKILL.md) uses a dressed overlay and checks legs, grips, contacts and timing. [Watch the workflow](https://youtu.be/ELTRgqyuwe4?t=373) |
| Animation from a video (a clip, a YouTube link or an AI-generated one) on Roblox R15 and R6 or the UE5 mannequin, with held weapons | [Video to Roblox mocap](skills/video-to-roblox-mocap/SKILL.md), which includes keyframe-coach |
| Stylized effects for Unreal Engine, from one sentence or your concept art | [Stylized Niagara VFX](skills/stylized-niagara-vfx/SKILL.md) plans the effect, drafts it outside the engine, builds it in Niagara, films it and checks the frames. It includes an [offline motion comparison viewer](skills/stylized-niagara-vfx/references/review.md). |
| A sword slash that follows your blade from guard to tip | [Sword Slash VFX](skills/sword-slash-vfx/SKILL.md) builds an elemental trail in Unreal Niagara and checks each marked cut. |
| A finished Niagara effect in Roblox Studio | [Niagara to Roblox](skills/niagara-to-roblox/SKILL.md) records each layer, rebuilds it with meshes and sprites, and compares both versions from matching cameras. |

## Installation

Each folder under [skills](skills) is an individual skill. In Codex, ask the skill installer to install a folder from this repository. For example, ask it to install `skills/vehicle` from `yorusd1/yoruskills`. A newly installed skill is available on the next turn.

If you already have a customized skill of the same name, compare your local copy before updating it. Tool and software requirements are documented in the individual skills.

## Try Roblox Anime Character

This one is made for Claude Code. Copy `skills/roblox-anime-character` into your Claude skills folder. It needs Blender 4.2 or newer and Python. Bring any image model for the concept, the paint and the face.

> Use roblox-anime-character. Make me a character from this picture.

It asks five things first: R15 or R6, muscular or blocky, how close to your picture in percent, the painting style and the image model. You approve the concept before anything is modeled.

What was tested: one full blocky R15 character went through every step. A full muscular character, a full R6 character, the blink and the Roblox Studio script have not been tested yet. The [README](skills/roblox-anime-character/README.md) covers setup and limits.

## Try Prompt to Animation

This one is made for Claude Code. Copy four folders into your Claude skills folder: `skills/prompt-to-animation`, `skills/video-model-to-editable-animation`, `skills/video-to-roblox-mocap` and `skills/keyframe-coach`. It needs Blender 5 or newer and Python with numpy, scipy and opencv-python. Bring any image model for the key poses.

> Use prompt-to-animation: a samurai draw cut, for R15, R6 and Unreal.

It asks which bodies, what is in the hands, whether somebody gets hit and how long it should be. Then it shows you twelve drawn key poses, and you change what you don't like before anything is animated.

What was tested: six finished moves were made this way and played in Roblox Studio and Unreal 5.8. The packed skill alone has made one more, a sword cut with two R15 bodies, in the hands of the session that wrote it. The [README](skills/prompt-to-animation/README.md) covers setup and limits.

## Try Yoru Game SFX

Ask Codex to install `skills/yoru-game-sfx` from `yorusd1/yoruskills`. Bring a recording or describe what the player does.

> Use $yoru-game-sfx to plan a wind attack. With my eyes closed I want to hear the pull, the launch, a sustained rush, a hit or miss, and the air settling. Show me the cue list before generating anything.

The [cue guide](skills/yoru-game-sfx/references/cues.md) covers short taps, long holds, changing surfaces and editor handoffs. The skill works with your preferred sound tools and includes no audio files.

## Try Yoru Game GUI

Ask Codex to install `skills/yoru-game-gui` from `yorusd1/yoruskills`. Choose a visual style and a motion independently. For example, try a paper inventory with an orbiting selection.

> Use $yoru-game-gui to design a relic inventory for my Roblox game. Use Paper pixel for the art and Orbit for the selection. Show me one concept and wait for my pick. Then separate the art, make Equip work and let me toggle the scenery while the menu opens.

Open [the lab](skills/yoru-game-gui/assets/lab.html) locally in a browser to try the combinations offline. Press **R** to replay the motion and **B** to hide the scenery. For concept art, use your preferred image model or your own artwork. The optional [Nano Banana 3 helper for the Google API](skills/yoru-game-gui/references/google.md) uses Node.js 20 or newer and previews the request locally by default.

## Try Video to Editable Animation

Ask Codex to install `skills/video-model-to-editable-animation` from `yorusd1/yoruskills`. Give it a copy of your rigged Blender scene and a reference clip. For example, try this with a running sword attack.

> Use $video-model-to-editable-animation to match this clip on my R15 rig. Show the overlay and side view. Keep the sword handle fixed against the front of the hand. Check the feet, the strike and the whole recovery. Save a new Blender file and reopen it to check the Action.

The [scene checks](skills/video-model-to-editable-animation/references/readback.md) run in Blender with NumPy. Python 3 can check the starting image and timing trace separately. You can use existing footage without a video generation service. [Keyframe Coach](skills/video-to-roblox-mocap/keyframe-coach) is an optional additional check.

## Try Stylized Niagara VFX

This one is made for Claude Code and Codex. In Claude Code, copy `skills/stylized-niagara-vfx` into your Claude skills folder. In Codex, ask it to install that folder from `yorusd1/yoruskills`. Then say in one sentence what you want. If you have concept art, a video reference or your own textures, give it those too.

> /stylized-niagara-vfx Golden lightning crashes down from the sky, splits a standing stone in an arena and bursts outward.

In Codex, start the same line with `$stylized-niagara-vfx`. You can also ask for more in one go:

> Use $stylized-niagara-vfx to build a ring of wind that skips across water twice. Mark both splash points first. Show me the result from the side and from behind the player.

It needs Unreal Engine 5 with Niagara and a way for your agent to work in the editor, such as an Unreal MCP connector or Unreal's Python scripting. The skill brings no connector and no textures. Its scripts need Python 3, NumPy and OpenCV with video and WebP support. They draw a quick draft without the engine, make burn-out fields for flames, lay film frames in rows and count flashes.

What was tested: Claude Code got the sentence above, a texture pack, an empty arena with the stone in it, and working build and film tools for Unreal Engine 5.8. It made the lightning in four builds. The draft script and the list of shapes people see by chance were added after that test. Frame cost and use in a running game were not tested.

The [overlay tool](skills/stylized-niagara-vfx/references/review.md) is optional. Its generated HTML contains the art and video frames you supply. Keep the review private unless you have permission to share those assets.

## Try Sword Slash VFX

Ask Codex to install `skills/sword-slash-vfx` from `yorusd1/yoruskills`. Supply a Blender scene with the sword equipped or a timed transform file and the blade’s cutting edge. Mark the strike windows so the trail stays off during wind-up.

> Use $sword-slash-vfx on my three-cut combo. Give it dark lightning with violet flashes. Keep the camera still and check the blade at each strike.

The [setup guide](skills/sword-slash-vfx/README.md) includes an offline test swing and instructions for Unreal Engine 5.8. The skill generates its own textures and can use compatible maps from your local project.

## Try Niagara to Roblox

Ask Codex to install `skills/niagara-to-roblox` from `yorusd1/yoruskills`. Open a blank test place in Roblox Studio and give Codex the path to your Unreal project.

> Use $niagara-to-roblox to list the Niagara systems in my project. Let me choose one. Show me a local Studio preview, compare it with Unreal from the same two cameras, and stop before uploading anything.

The [setup and walkthrough](skills/niagara-to-roblox/SKILL.md) cover Windows, Unreal Engine 5.8, Visual Studio C++ tools, Python dependencies and Studio. The kit replays a recorded take. See the [limitations](skills/niagara-to-roblox/references/limits.md) for effects that depend on the camera or live game state.

## Attribution

See [Licensing](LICENSE.md) and [Sources and licenses](SOURCES.md) for the upstream notices, pinned revisions, and local adaptations. Individual licenses apply to their respective folders. The tree generation kit includes its own noncommercial terms and an exception permitting commercial use of generated outputs.
