# roblox-anime-character

A skill for Claude Code. Give it a picture or an idea, and it makes you an original anime character for Roblox: concept art, body, modelled clothes, hair built lock by lock, a painted texture, an anime face that blinks, and the files for Studio.

Every mesh is built by Claude in Blender. No 3D generator is used. An image model of your choice (Nano Banana 3 by default) draws the concept and paints the clothes and the face.

## Install

Copy this folder to `~/.claude/skills/roblox-anime-character` (on Windows `C:\Users\YOU\.claude\skills\roblox-anime-character`), or drop the `.skill` file into Claude. Start a new session.

You need:

- **Blender 4.2 or newer** (blender.org, free; tried with 5.2 and 5.3)
- **Python 3.10 or newer** with `pip install numpy opencv-python pillow`
- **An image model**: a connector in Claude (Higgsfield, Krea, fal, Replicate, Google ...), or any image app you use by hand
- **Roblox Studio** for the last step

`python scripts/check.py` tells you what is missing.

## Use

```text
Use roblox-anime-character. Make me a character from this picture.
```

It asks five things and then works:

1. **R15 or R6?** (R15 is the tested one)
2. **Muscular or blocky body?**
3. **How close to your picture, in percent?** 50 keeps the kind of hero and the colours, 70 looks as if it came from the same show. The face, the symbols and the name are always new.
4. **Which painting style?** Flat anime with ink lines, soft watercolour, plain toy colours, thick 1990s cel, or your own words.
5. **Which image model?**

A blocky character stays at 5,000 triangles or fewer, a muscular one at 10,000, everything he wears included. The export takes the limit from the body and writes nothing over 10,000.

You see the concept before anything is modelled. Say what you want changed then: it is cheap at that point.

A full character takes four to six pictures from the image model and some hours of Claude's work. A quick, simpler one: say "quick version".

## What is in here

| | |
|---|---|
| `SKILL.md` | the nine steps |
| `references/` | design, bodies, clothes, hair, paint, face, image models, Roblox |
| `scripts/run.py` | starts any of these scripts in Blender, wherever Blender is installed |
| `scripts/body.py` | the grey body, muscular or blocky, R15 or R6, and the layout to draw on |
| `scripts/kit.py` | shapes for clothes and hair |
| `scripts/hairdo.py` | a whole head of hair to start from: short, spiky or long |
| `scripts/views.py` | pictures from all sides, poses, the triangles, a search for holes, bare strips and flickering surfaces |
| `scripts/match.py` | the model against the drawing |
| `scripts/sheet.py` | the flat picture for the clothes: out to the painter and back |
| `scripts/face.py` | the face and the blink |
| `scripts/export.py`, `attach_to_rig.luau`, `blink.luau` | into Roblox |

## Works better with

These free skills from the same place do single steps better: `roblox-anime-wardrobe`, `blender-image-to-3d`, `model-characters`, `sculpt-models`, `game-asset-modeling`, `uv-guided-texturing`, `keyframe-coach`, `video-to-roblox-mocap`. Get them at https://github.com/yorusd1/yoruskills. Without them it works too.

## Honest limits

- One quick character went through every step with this skill alone, on the blocky R15 body, without a blink. The muscular body and R6 went through clothes, hair, seven poses and the export, not through paint and face.
- `attach_to_rig.luau` and `blink.luau` have not been run in Studio yet, and nothing was tried in a live game. Tried on Windows only.
- The starter hair has a flat crown and many small locks. A good head of hair takes several rounds of your own changes: that is where the time goes.
- The characters are for your own game. Roblox's avatar shop has stricter rules (one mesh a body part, about 10,700 triangles, layered-clothing cages, a review).
- Coats, sashes and long hair are stiff: each piece moves with one body part.
- Don't upload copies of known characters. Roblox takes them down, and this skill is made to give you your own.
