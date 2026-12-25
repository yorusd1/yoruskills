# Prompt to animation

You write a move in one sentence. The skill turns it into an animation you can edit in Blender, for Roblox R15, Roblox R6 and Unreal's mannequin. No mocap, no video to trace.

## Start

Say this to Claude Code:

> Use prompt-to-animation: a samurai draw cut, for R15, R6 and Unreal.

It asks which bodies, what is in the hands, whether somebody gets hit, how long it should be and which image model you use. Then it shows you twelve drawn key poses. You say which ones to change before anything is animated.

## What you need

- Claude Code and Blender 5 or newer.
- Python with numpy, scipy and opencv-python.
- An image model for the key poses. We used Nano Banana 3: one sheet cost us 12 to 21 US cents.
- These three skills from the same repository, next to this one: `video-model-to-editable-animation`, `video-to-roblox-mocap`, `keyframe-coach`.
- For Unreal: the mannequin out of your own project. Without Unreal the skill builds a plain jointed person to draw and pose with.

Copy the four folders into your Claude skills folder.

## Honest limits

- We made six moves this way: a samurai combo, two martial arts combos, charged punches, a sword with wide cuts and a rifle with its reload. That was one long session with somebody looking at every step. The skill is that way of working written down. Nobody has run the packed skill from the first sentence to the last frame yet.
- The scripts of the other three skills were each tried on those moves. The ones in this folder are newer: they rebuilt the twelve samurai poses from the drawing, on the plain person and on R15. What they give you is a start, a third or more of the poses still needs its feet, wrists or depth corrected.
- We played all six moves in Roblox Studio on R15 and R6 and imported them into Unreal 5.8 onto the mannequin. They stand where they stood in Blender. That was in empty test projects, not in a finished game: blending with your walk, sounds and hits are yours to do.
- It finds broken arms, twitches and sliding feet. It can't tell whether a move feels good. You have to look.
- It takes hours for a move with several hits, not minutes.
- It is not triple A yet.
