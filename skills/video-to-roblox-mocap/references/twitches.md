# Twitches: snaps, flicks and what happens between the frames

Every pose can be right and the motion still twitch. A viewer sees it at once and can't say where; the person who made it looks at
stills and finds nothing. So it is measured, on every body of the **saved, reopened** file:

```
blender -b --factory-startup "scene.blend" --python-exit-code 1 -P scripts/twitch_check.py -- [--rig NAME] [--held Sword]
```

```
TWITCH R15 (320 frames): 2 to look at
  snap        61-62  LeftFoot: 49 degrees
  between   284-285  RightHand: 17 degrees
```

It reads each frame and two moments between it and the next. `--held` adds a held object that moves on its own, `--allow
"LeftFoot:60:63"` lets a stretch through after somebody has looked at it, `--fine 3` holds a slow move or a close-up to a third
of the limits. It exits with 1 when something is found.

| It says | What happens | What makes it | The cure |
|---|---|---|---|
| **snap** | one or two frames turn or move several times as far as the frames before **and** after | two sets of keys for the same part a frame or two apart; a foot that is "on the floor" in one frame and "in the air" in the next, with another rule for the knee and the toes in each; a clean-up step that switches on | delete the double keys; write a step as one smooth curve from lift to landing, foot, knee side and toes alike, with the real speed at both ends |
| **flick** | out and back within one frame | one bad key; a pole or a hinge that finds another answer for a single frame; the toes left behind | draw the part's way anew from the last good frame to the next good one |
| **between** | the frames are fine, the curve isn't: it passes a frame, or the gap between two, much faster or another way than the steps beside it | handles that are too long or too steep, mostly after keys were thinned out or fitted to whole frames only | fit the half frames too, or shorten the handles; more keys where the part turns round |

A blow is none of these. It speeds up over several frames or stops within one, and that is on **one** side of its fastest frame.

**Measure the standing feet again after every cure.** A leg drawn anew over a landing, or a foot turned back on its sole, takes the foot
off the spot it stood on, and that shows as a slide of a frame or two. Give it back its spot for as long as it stands, and let the
correction fade out while the foot is in the air.

## The double image

Motion blur is what gives a "between" away. The renderer opens the shutter for a third or half of a frame and draws what passes
in that time. If the hand goes 15 units a frame on both sides of a frame and its curve runs through that frame at 27, the
picture shows it twice, one beside the other. Rendering the picture again gives the same picture. The step from frame to frame
is even, and half way between the frames the hand is where it should be: only the speed **at** the frame tells. In a game engine
the same curve is a shiver on a screen that runs at another rate than the clip.

Fitting curves to a dense motion: hold the fit to the frames and to the moments half way between them, and give the half frames
more tolerance, not none. Two keys in neighbouring frames tie each other's handles: when the way between them is off, a key on the
frame before and one on the frame after set them free.

## A block leg that flips

Where a foot is lifted only a little, the R6 rule changes between standing and in the air and back, and the block can flip by up
to 41 degrees in one picture. The check may not name it. Give such a step one even turn: the sole goes straight to its new place,
the block swings over it.

## First-person arms

Hands that fill the screen show a twitch five times smaller. Give the check the height of what the camera sees where the hands
are, and finer limits: `--height 2.35 --fine 4`.

## What it doesn't see

A motion that is smooth and wrong: weight, timing, a foot that slides slowly, two bodies that miss each other. And it can't know
what is meant: a head that is knocked round by a fist may well snap. Look at each place it names, once at speed and once frame
by frame, then cure it or allow it by name.
