# The face

A Roblox head is nearly a block with a flat front, so an anime face is a flat picture on it. That is a gift: the image model can paint it straight, at full size, exactly where it will sit. This is the one part of the character where the model's own picture is the final texture.

## 1. A rough one in hard shapes

**Measure first**, in shares of the face's width and height, from the concept's front view: how high the eye line lies, how it slants from corner to corner, how much of the iris the lid covers, how much white is free, where the brow starts, bends and ends, how wide the mouth is and how high its corners. Faces that were only asked for in words ("sharp eyes, confident") came back with the right hair and the wrong man.

```
python S/face.py example C/face.json --look calm        # or hard, or young: the nearest one to start from
python S/face.py layout  C/face.json --out C/face/rough.png
```

`face.json` holds places in head units (x from the middle to the head's edge, y from chin to top) and colours. Change the numbers until the rough face has the right **look**: that comes from very few things.

| For | Do |
|---|---|
| Hard, dangerous | brows low, touching the upper eyelid, sloping steeply to the nose; upper lid one heavy bar; small iris, half covered |
| Calm, above it all | brows straight, lids half down, iris a little covered by both, mouth a short level line |
| Young | eyes bigger and lower on the head, brows thin and higher, small nose, no lines under the eyes, no cheek shade |
| Old, tired | eyes narrower, one line under each, two short lines beside the mouth, heavier brows |
| Friendly | outer corners of the eyes level or lower, big iris with one light, mouth corners up |
| Cold | tiny iris, no light in it, much white |

The upper and the lower lid run through one point (a pointed, narrow eye) or through two (a round, open one): `"top": [[0.28, 0.54], [0.50, 0.545]]`. `"shaded": false` takes the shade under the brow away, which a young face doesn't have. What isn't in the list goes into `"more"` as a line or a filled shape.

**Hard edges matter.** A soft, blurred rough gives a soft, blurred face. The model keeps the character of the shapes you hand it.

Where things sit on a Roblox head: eyes a little under the middle (y about 0.45), brows close above, mouth at 0.16 to 0.20, everything within 65 percent of the width, because hair covers the sides. The nose is one small shade and one short line.

**Try it on the head before you pay for anything**: `face.py lay` takes the rough one too. Look with hair and collar on. What is wrong there stays wrong, because the image model finishes a face and doesn't change it.

## 2. Let the image model draw the real one

First picture: the rough. Second picture: your own finished concept (cut out the front view's head, large). 1:1, 2K is enough. A finished face of another character of yours helps too, as a third one: "take from it only the finish: how the line swells and how flat the colours are".

```text
The first picture is the flat texture for the front of a 3D character's head, seen straight on: a square of plain skin in a thin grey frame, with his features blocked in as hard, rough shapes. Everything in it is where it belongs. Draw the finished face over it, the way the lead artist of a big, polished anime draws a hero's close-up, as a clean cel.

Who he is: [age, temper, one line].

What stays exactly as it is: the square picture and its thin grey frame; the plain skin round the features, out to the frame on all four sides; the place, the size and the tilt of the eyes, brows, nose and mouth. It is seen dead straight from the front. No head shape, no neck, no ears, no hair, no background.

What you draw, sure and clean:
[Eyes: how the upper line runs, how thick, where it is thickest; the iris: size, colour, how it is lit; the lower lid.]
[Brows: shape, thickness, single hairs or one plane.]
[Nose, mouth, chin: how few lines.]
[Shade: under the brow, beside the nose, under the lower lip; one flat tone with a hard edge.]
Skin: one flat, even tone everywhere, the same up to the frame. No gradient, no shine, no blush.

The second picture is his approved drawing. Take from it who he is and how he is drawn. Do not copy its size or its cut.

Leave out: hair, a fringe, a hairline, a face outline, cheek contours, ears, neck, freckles, sweat, scars, make-up, light from a lamp, a soft airbrush look, letters, a watermark. No blood.
```

Judge it large and tiny. Tiny (40 pixels wide) it must still have a look. Judge it on the head too: hair changes a face.

## 3. The blink

Never draw a new face with closed eyes. Close the eyes **in this one**:

```
python S/face.py blink C/face.json --calm C/face/face.png --out C/face/blink_rough.png
```

This covers both eyes with skin and puts one bowed stroke where the lashes close. Send it, with the finished face as the second picture:

```text
The first picture is a finished anime face as a flat square texture; only its eyes have been roughly closed. Finish the two closed eyes in the same hand as the rest: each is one smooth, dark line of lashes that hangs in a shallow bow, thickest in the middle and running out thin at both ends, with [a short lash or two at the outer end] and one thin, light crease above it. The lids are plain skin.
Everything else stays exactly as it is, to the pixel: brows, nose, mouth, skin, shade, frame.
The second picture is the same face with open eyes. It shows the hand and the width of the lines.
Leave out: open eyes, tears, make-up, new lines, letters.
```

Look at the rough before you send it: the painter turns every scrap of an old eye corner into a mark. A brow that rests on the eye is wiped away with it; then take only the eyes from the result (below), and the brow stays the calm face's own.

**Refused by a filter?** Closed eyes under an old scar can be read as an injury. Say it peacefully: "closed", "awake and well", "very old and long healed, no wound, no red".

A small break in a line (a mouth that stops for ten pixels) is closed by hand with one stroke in the line's own colour (Pillow or OpenCV); no new picture for that. If the model changed anything besides the eyes, take only the eyes from it: the tool writes a mask (`blink_rough_mask.png`), white where the picture may change.

## 4. On the head

```
python S/face.py lay C/character.blend --face C/face/face.png --blink C/face/blink.png --out C/face
```

It cuts the frame off, brings the skin to the body's tone (`--skin R,G,B`, or the face's own), lets the picture run into plain skin at its edge so no square shows, and maps it straight onto the head's front. The rest of the head gets plain skin; hair covers most of it.

When it says that a part of the face is a full, clean red (red eyes, a red mark), see "Moderation" in `roblox.md`.

Then look: from the front beside the drawing, from three quarters (the face must not stretch over the edge: move the features inward if it does), and with body and face in one picture: one skin?

## 5. In the game

Two textures of the same size. A small script shows the closed one for about a tenth of a second every three to six seconds, sometimes twice in a row: `S/blink.luau`. The same way you can add an angry face, a hurt one, a winning one: always made from the calm picture, so he stays himself.
