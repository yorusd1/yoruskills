---
name: roblox-anime-character
description: Make a complete, original anime character for Roblox from a picture or just an idea. Concept art drawn on the Roblox block body, a muscular or blocky body, real modelled clothes, hair built lock by lock, a hand-painted texture, an anime face that blinks, checked against the drawing from four sides and exported for an R15 or R6 rig. Every mesh is built by Claude in Blender with no 3D generator; an image model of the person's choice (Nano Banana 3 by default) draws the concept, the clothes sheet and the face. Use it whenever someone wants an anime character, fighter, hero, villain, OC, NPC, skin, outfit or avatar for Roblox, wants their favourite look turned into their own Roblox character, asks for an anime face, anime hair, abs or a muscle body on R15 or R6, or wants a blocky Roblox figure to look like an anime cel, even if they don't say "skill", "R15" or "Blender".
---

# Roblox anime character

One picture or one idea in, one finished character out: original, on Roblox's own block body, painted like an anime cel, ready for Studio.

`S` below is this skill's `scripts` folder. Give every character a folder of its own, called `C` below. `python S/run.py SCRIPT ...` starts a script inside Blender: it finds Blender by itself, leaves the person's add-ons out and opens no window.

## What makes these characters work

Three things decide the quality, and most failures come from skipping one of them.

1. **The drawing comes before the model.** A good concept, drawn on the real block body from four sides, turns modelling into measuring. Without it you invent as you go and the figure stays generic.
2. **An image model paints, geometry decides.** The body, every garment and every lock is built by you, in code. The image model only ever paints on flat sheets whose shapes you fixed. So the character stays the same from every side and nothing melts.
3. **The first version is never good.** Lay the model over the drawing, find the biggest difference, fix that, look again. Big shapes first. This loop is where the quality comes from, not a clever first try.

## Ask five things first

Ask before you make anything. The picture alone doesn't answer them, and each one changes the work. If the question tool takes four at a time, put the fifth on a second card right after. When the person already said something, don't ask it again. When they say "you choose", take the default and say so in one line.

| | Question | Default | What it changes |
|---|---|---|---|
| 1 | **R15 or R6?** | R15 | R15 has fifteen parts and bends at elbow, knee and waist. R6 has six stiff ones. The characters this skill grew from were all made on R15. R6 uses the same steps on the R6 body, but no full character has been finished on it yet: say that. |
| 2 | **Muscular or blocky?** | Muscular when chest, belly or arms are bare or the shirt is tight, else blocky | Muscular is the same block with the muscles raised out of its skin. Blocky keeps the plain block and lets the clothes do the work. |
| 3 | **How close to your picture, in percent?** | 50 | Which traits stay and which become new. The list is below. |
| 4 | **What painting style?** | Flat anime planes with ink lines, matte | The words in every picture request. Others that work: soft watercolour, plain toy colours, thick 1990s cel, clean modern cel. |
| 5 | **Which image model?** | Nano Banana 3 | Who draws the concept, the sheet and the face. Any model works that edits a picture and takes reference pictures. `references/image-models.md` |

Then say in two lines what you will make, and what the pictures will cost if they cost money. A full character usually takes four to six pictures: one or two concepts, one or two sheets, one face, one blink.

### What the percentage means

A bare "70 percent" says nothing to an image model. Turn the number into two lists, trait by trait, and write both into the concept request.

| From about | This stays like the picture |
|---|---|
| 15 | the mood |
| 25 | the kind of hero (a monk, a swordsman, a knight) |
| 40 | the family of colours |
| 55 | the kind of clothes, and how much skin they show |
| 65 | the hair: its shape and its colour |
| 70 | the way it is drawn: line, shade, the shape of the eyes |

Hair, eyes and the main colour carry the likeness. With those three close, everyone sees where it comes from, whatever he wears; the clothes can be your own without anyone missing something, as long as the big blocks of colour sit where they sat.

**Always new, at any number:** the face, the patterns, the symbols and logos, the name, the trims, the fastenings and the accessories. At about 70 it looks as if it came from the same show, and nobody can say who it is. 100 is a copy of somebody else's character: say so, say that Roblox can take copies down, and offer 70.

## The nine steps

**Build light from the start.** The limit belongs to the body, everything included: **5,000 triangles for a blocky character, 10,000 for a muscular one.** Share them out before you model. Eighteen finished ones took:

| | Hair | Head, hands, bare skin | Clothes and gear |
|---|---|---|---|
| Blocky, 5,000 | 2,000 to 3,200 | 380 | 1,400 to 2,600 |
| Blocky with a helmet | | 380 | the helmet 1,000 to 2,200, clothes 2,400 to 3,600 |
| Muscular, 10,000 | 3,000 to 3,800 | 1,100 to 2,600 | 4,200 to 5,200 |
| Muscular in armour, or with a big hat | 1,500 | 800 | 7,600 |

The shapes in `S/kit.py` come out light when you leave their numbers alone. Count while you build. Don't model fine and shrink it at the end: a reducer is good at big calm cloth and bad at everything thin, so hair, rims and straps turn into chips. And what stands off by less than 0.04 isn't seen as depth in a game: folds, seams, trims and strands belong in the paint.

Each step ends with something you looked at, at full size. Keep a copy of every stage (`C/stages/`): people love to see how it was made, and you can go back.

First, once: `python S/check.py`. It finds Blender and the Python packages, and tells which of the helper skills are installed.

### 1. Read the picture
Skills: `roblox-anime-wardrobe`, `blender-image-to-3d`

Look at the picture and write down what makes it work, in words: the kind of hero, the mood, the shape of the hair as a silhouette, the clothes piece by piece, how much skin, the colours, the way it is drawn. No names. **Only the words go to the image model, never the picture**: a picture of a known character gives you that character back. Save it as `C/brief.md` with the two lists from the percentage. `references/design.md` shows a good one. When there is only an idea and no picture, write the same page from the idea; the percentage falls away (`PERCENT none, everything is ours`) and question 3 isn't asked.

### 2. Draw the concept
Skills: `roblox-anime-wardrobe`

```
python S/run.py body.py --rig R15 --body muscular --out C/body.blend --layout C/layout.png
```

`--rig R6` and `--body blocky` are the other choices.

This draws the grey body from the front, his left, the back and his right, all at one scale, and writes `C/layout.json` with the places. Sketch the character over it in flat, rough colours if you can (hair as one shape, clothes as blocks): the closer the sketch, the better the drawing obeys. Then have the image model draw the finished character over that layout. The request that works is in `references/design.md`.

Save the one you keep as `C/concept.png`, in the size it came in (`match.py` and `sheet.py` scale it to the layout by themselves). Judge the drawing before you build anything: the four views stand where the layout has them, the body is still a block (not slimmer, no neck, no fingers), one thing is the same thing in every view, his left is his left everywhere, and it is a new character. If one of these fails, change the words and draw again. A wrong concept costs one picture now and a whole day later.

Show it to the person. This is the moment to change their mind.

### 3. The body
Skills: `model-characters`, `sculpt-models`

`body.blend` already holds it, with all joints where Roblox has them. Keep every part, its name and its joint: that is what makes any animation fit. For other muscles than the ones it comes with, raise them out of the skin, never stick lumps on. `references/bodies.md`

### 4. The clothes
Skills: `roblox-anime-wardrobe`, `game-asset-modeling`

Write `C/clothes.py` with the shapes of `S/kit.py` and run it on the body. Read every place and size off the drawing in studs (the layout gives pixels a stud). Three rules carry it: **slim**, so it lies on the body and stands off only where the drawing says; **thick rolled edges**, so cloth never looks like paper; **folds only where cloth gathers**, at belt, knee and elbow. Every piece belongs to one body part, by its name. `references/clothes.md`

```
python S/run.py C/clothes.py --open C/body.blend                                 (your script ends with kit.save("C/clothes.blend"))
python S/run.py views.py C/clothes.blend --like C/layout.json --mode clay --out C/look
python S/run.py views.py C/clothes.blend --pose kick --holes --out C/look
```

`clothes.py` always starts from the bare `body.blend` and rebuilds everything, so running it again never doubles a piece. A short example of such a script stands in `references/clothes.md`.

Then make him kick, crouch and reach. Standing still hides most faults. Where a hole opens, the cloth has to be split: one half stays with the hips, one rides on the thigh. `--holes` names open cloth, skin that comes through cloth, strips of skin that come out between two garments, and pieces that lie in one plane, which flicker in a game. Look at the pictures yourself too: cloth can be closed and still hang wrong. `--pose all` takes two to four minutes; while you work on one piece, one pose is enough.

The joints are the hard part, so take the kit's shapes for them: `trousers()`, `sleeves()`, `shoe()`, and `shirt()` for a tight shirt on the muscular body. They were bent in every pose and stay closed. A jacket goes on under its hem, close to the body, down behind the belt (the example shows it).

### 5. The hair
Skills: `model-characters`, `blender-image-to-3d`

This is what makes it anime, and what goes wrong most. Start from `S/hairdo.py` (a full core and 50 to 60 locks in overlapping rows: short, spiky or long) and change it lock by lock in `C/hair.py` until it is the drawing's hair. Each lock has a root in the scalp, one swell and one sharp point. Three sizes, uneven steps, small ones over the roots of the big ones, and pointed ends all the way round, also at the face and the nape. From the front a bad hair can look fine; **turn him: from the side it must not be a helmet**. `references/hair.md`

```
python S/run.py C/hair.py --open C/clothes.blend                                 (ends with kit.save("C/character.blend"))
python S/run.py views.py C/character.blend --turn 8 --mode clay --out C/look
python S/run.py views.py C/character.blend --pose all --holes --out C/look       (also names every gap in the hair where skin or sky shows through)
```

So the order is always body, clothes, hair: after a change in `clothes.py`, run `hair.py` again too.

### 6. Paint it
Skills: `uv-guided-texturing`

**First match the grey model to the drawing** with the comparison of step 8, five to ten rounds. Painting gives every piece its place on the sheet, and running `clothes.py` or `hair.py` again after that makes a new file without paint.

```
python S/sheet.py lay   C/character.blend --out C/paint          (every piece flat, on one square)
python S/sheet.py rough C/character.blend --drawing C/concept.png --like C/layout.json --out C/paint
```

`rough.png` is the sheet with every piece in its own colour, the drawing's folds laid on where the drawing shows them, and each lock of hair as three clean planes. Look at it at full size, then give it to the image model to paint over, with the concept as the second picture. Then:

```
python S/sheet.py take  C/character.blend --painted C/paint/painted.png --out C/paint
```

It checks that nothing moved, brings the tones back to the ones you sent, and puts the picture on the model. **No light, no shine and no cast shadow in the paint**: the game makes the light, and painted light stands still while he turns. The request, and how to mend what comes back wrong, in `references/paint.md`.

### 7. The face
Skills: `uv-guided-texturing`, `roblox-anime-wardrobe`

```
python S/face.py example C/face.json                                             (then change its numbers)
python S/face.py layout  C/face.json --out C/face/rough.png
python S/face.py blink   C/face.json --calm C/face/face.png --out C/face/blink_rough.png
python S/face.py lay     C/character.blend --face C/face/face.png --blink C/face/blink.png --out C/face
```

The face is a flat picture on a flat head. Draw a rough one yourself with hard, straight-edged shapes: eye line, brows, irises, nose, mouth. A soft guide gives a soft face back. Lay the rough one on the head first, with hair and collar on, and look: the image model finishes a face, it doesn't change what is wrong in it. The image model draws the real one over it, and a second time with the eyes closed, so he can blink. `references/face.md`

### 8. Make it match
Skills: `blender-image-to-3d`

```
python S/match.py C/concept.png C/look --like C/layout.json --out C/look/match.jpg
```

It lays the outlines over each other in all four views and names the biggest differences, in studs, with their place. When it says the whole outline is too fat or too thin, change that first. Then fix the first place, only that one, and run it again. Then look at the grey views beside the drawing: what does your eye catch first? That is next. Stop when the next difference is smaller than you would see in the game, usually after five to ten rounds.

The rounds that change shapes belong before the paint (step 6 says why). Now it is about what the paint shows: look at the painted views beside the drawing. What you still want to change in a shape, change in the painted file itself by moving points.

### 9. Into Roblox
Skills: `roblox-anime-wardrobe`, `keyframe-coach`

```
python S/run.py export.py C/character.blend --out C/roblox --name NAME
```

It writes one FBX and one GLB with every piece in place, brought down to the body's limit: 5,000 triangles for a blocky character, 10,000 for a muscular one, body, head, clothes and hair together. `--budget` sets another number; over 10,000 it writes nothing. First it drops what nobody can ever see, then it closes the edges that change least; the painted picture stays valid. That is meant for the last few hundred triangles. When it warns that what it took shows, go back and build the pieces it names lighter. Look at what it wrote beside the full one, close up, hair first (`python S/run.py views.py C/roblox/NAME.glb --mode painted --out C/look/light`): a lock that turned into a splinter or a rim that turned ragged is built again, not accepted. In Studio, `S/attach_to_rig.luau` hangs the pieces on a stock rig. Play an R15 (or R6) animation and look for limbs going through cloth. How to import, the matte look, lighter versions for a game full of players: `references/roblox.md`.

Uploading to Roblox goes under the person's account: ask before every upload.

## Quick version

When the person wants something fast, or wants to try the skill, say what it leaves out and do this: one concept; the body as it comes; the six to ten garment pieces that make the outline; the starter hair with the drawing's big points and fringe changed in; one sheet; one face without a blink (leave `--blink` out of `face.py lay`); two rounds of matching; export. Steps 1 to 9 stay in their order, with the same commands. It looks good from a few steps away and can grow into the full one, because every file is the same.

## When a helper skill is missing

This skill works alone; the others make single steps better. They are free at https://github.com/yorusd1/yoruskills. If one that a step names isn't installed, say it once, go on with the reference file here, and don't stop.

## Rules for every picture request

- Say what stays and what may change, piece by piece. An image model does what the words say, also the careless ones.
- Name shapes, materials and tones. No names of characters, shows, games, studios or artists.
- Put a "leave out" list at the end: text, logos, watermark, extra views, shine, glow, blood, bones, whatever the last picture got wrong.
- Paid pictures: say the price first. Keep the request, the pictures you sent and the untouched result.
- Look at every result at full size before it goes on the model. Nothing that could be read as something rude or bloody goes to Roblox: moderation is strict, and it looks at plain outlines too.

## At the end

Show the drawing and the model side by side from four sides, the face open and closed, one moving clip, and his triangles (`views.py --mode wire --turn 2`): people ask for that one. Say what was tested and what wasn't (nobody tried it in a live game, say so), the number of triangles, and what you would make better next.
