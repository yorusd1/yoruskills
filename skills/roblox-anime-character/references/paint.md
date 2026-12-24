# Painting the sheet

The image model can't paint a 3D model, only flat pictures. So the pieces lie flat on one square, you block the colours in, the model paints over them, and the sheet goes back on. What you decide with geometry stays; what it adds is the hand.

## Before you send anything

`sheet.py lay` puts every piece at one scale on one square. Look at `guide.png`:
- Upright and in one piece. A belt lies as one long strip, a trouser leg as one sheet with its seam inside the leg. A piece cut into scraps can't be read by a painter and comes back as noise.
- Big things big. 250 to 350 pixels a stud on a 4096 sheet look sharp in close-ups. If you are far below, leave out what nobody sees (`--skip`), or let tiny metal parts keep a plain colour.
- What nobody sees (skin under a coat, the inside of a boot) gets a small place by itself, so the visible pieces get more.
- Mirrored arms and legs share one place. If the two sides are meant to differ (a bandage on one arm), that is a piece of its own.

`sheet.py rough` gives every piece its plain tone (its material's, tuned to the drawing), lays on the folds and shade the drawing has inside that piece, and draws each lock of hair as three planes. A piece never takes a neighbour's colour, so drawing and model needn't match to the pixel. For that the materials in `clothes.py` need the right colours and telling names: `skin` in the name of bare skin, `hair` in the name of hair. Look at `rough.png` at full size and mend it with a few strokes before it goes out:
- **Every piece in its own flat colour**, no stray bits of a neighbour. Wrong everywhere on one piece? Its material's colour is wrong: change it there.
- **Shade where something lies on top**: under the belt, under the cuff, under the chin, inside the hood. Flat and hard-edged.
- **Folds as lines with a direction**, where the drawing has them.
- A hard step you leave in comes back as a drawn line. A soft smear comes back as mud. **What the sheet shows comes back finished**: half a fold or a streak of light that `rough` read off the drawing is an accident, not cloth. Wipe it.
The rougher the sheet, the more the painter invents. The painter keeps shapes and improves the hand; it does not design.

## The request

Send `rough.png` first and the finished drawing second. Ask for 1:1 at 4K.

```text
The first picture is the unfinished paint sheet of a 3D game fighter: the pieces of his [coat, trousers, bare forearms, shoes ...], cut open and laid flat on plain mid grey. All colours are blocked in, the folds and the shade are only sketched. Finish this sheet the way the lead cel painter of a big, polished anime would. It is flat paint on a flat sheet. The game itself adds light and shadow later.

The pieces:
[Row by row from the top, so that nothing is mistaken for something else: "Top left, the biggest piece: one half of the coat's skirt, midnight blue. Top middle: the front of the shirt, white." ... The list is in pieces.json; say what each one IS. Name the long bars one by one: a bar without a name, next to a list with "belt" and "goggles" in it, comes back with a belt or goggles painted on.]

What stays exactly as it is: the square picture, the plain grey ground, every piece's place, size and outline to the pixel, which piece has which colour, and the place, direction and length of every fold line and every patch of shade. Nothing is moved, turned, added or left out.

What you improve, with a sure hand:
[Material by material: "Coat: one flat midnight blue. The darker patches become long, slim planes of a deeper, cooler blue with hard, clean edges that run out in sharp points. Every sketched fold line becomes one thin, dark ink line that tapers to a point at both ends. Between the folds the cloth stays plain and empty." ... "Bare skin: one flat, warmer, darker plane under each muscle, few thin lines."]

The second picture is his approved drawing. It shows how the finished cloth, folds and colours must look and whose hand draws them. Take the manner from it. Nothing else of it goes onto the sheet: no face, no hair, no buckles, no outlines round the figure.

Leave out: stitches, buttons, buckles, patterns, veins, scars, a glow, metal shine, highlights from a lamp, airbrush, cast shadows, dirt, paper grain, cloth texture, emblems, letters, new pieces. No text, no logos, no watermark. No blood, gore, skulls or bones.
```

**Other painting styles:** change the first and the "what you improve" part, nothing else. *Soft watercolour*: "broad, matte strokes of thick watercolour, two or three tones a colour that touch with a soft edge, darker where things overlap, lighter along rolled edges". *Plain toy colours*: "one flat colour a piece, one slightly darker plane under overlaps, no lines". *Thick 1990s cel*: "bold black lines that swell and taper, one hard, much darker shade". *Matte gouache*: "broad strokes that all lean the same way, crisp edges, dry split ends; most of the cloth is its plain ground; four tones a material, close together". In numbers, for strokes of your own: the light about 20 (of 255) above the ground, the shade about 10 below, worn edges about 45 above, and only the line far away, a dark colour and never black; strokes 0.12 to 0.30 stud wide. A fold is one dark line that swells and runs out to a point, a slim shade beside it, a short light stroke on the other side. It stays open at both ends: a dark shape that closes reads as a hole, and on red cloth as a cut.

## What comes back wrong, and what to do

| You see | Why | Do |
|---|---|---|
| A whole coat, collar or figure painted across the pieces | it saw the drawing and the word "coat" | Send the sheet again without the drawing. Call the pieces "flat cut pieces of cloth, like swatches on a table", by place and colour only |
| Colours shifted: skin redder, white pink, black grey | every image model does it | `sheet.py take` brings each piece back to the tones you sent |
| A dark line round every piece | it draws outlines | `take` puts the plain colour back there and lets the paint run into the gutters |
| A buckle, goggles, a boot top on a piece that has none | leftovers of the drawing in the rough sheet, or a loose piece list | `take` takes out what has a colour that piece never had, and names it. In a colour the piece does have (brass on sand) you must see it yourself: paint it out in `took.jpg`'s place on `painted.png` and take again |
| New seams, buttons, a zip, strokes across a calm chest | the words left room | paint them out with the colour beside them (Pillow or OpenCV, a clean stroke, never a blur), or ask again and name it under "leave out" |
| A muscle drawn as a cut or a wound | too many short lines on skin | say "at most two or three thin lines on a whole arm" |
| The right folds, but also a line where there was none | an empty piece invites the painter | say it of each empty piece: "wherever a piece is empty now, it stays empty cloth" |
| A seam across the elbow or the knee | the sleeve lies on the sheet as two pieces | on the model it is one cloth: paint the seam out on both sides with the cloth's plain tone |
| Cords, rings, buttons come back as shiny chips | too few pixels to paint | leave them on the sheet and fill them afterwards with one plain tone of your own |
| A flower, a stripe or a border cut off in a straight line at a joint | it ends right at the lap of two halves | a motif keeps 0.04 clear of a lap; judge a border with the joint bent |
| One side of a mirrored piece reads wrong, letters or an emblem turned round | shared places | keep emblems off shared pieces, or `lay` that piece with its own place |
| Everything softer than the drawing | the sheet was soft, or 2K instead of 4K | harder shapes in the rough sheet, larger size |
| The pieces moved | `take` stops and says so | ask again; put "to the pixel" next to place and outline |

One good sheet with three places mended by hand beats a fifth try. Every try costs money and changes what was already good.

## Hair, metal and small things

Hair takes paint best by rule, not from the image model: one flat main tone, one hard-edged darker side, one narrow light plane along the ridge, two or three thin lines from the root that follow the lock. The strips of the locks run from root to tip on the sheet, so a stroke down the strip follows the hair. Paint them yourself with Pillow, or let the image model do them as long as each lock is a wide enough strip.

Metal, horn, teeth, buckles: plain tone, a darker lower half, one hard light. No mirror shine: the game's light moves, painted shine doesn't.

## Ink lines on the model

A drawing has a dark line where one piece ends on another. On the model a thin dark line painted onto the **lower** piece along the upper one's edge does the same and pulls the whole figure towards the drawing. Keep it thin (about 0.012 stud), let it run out, and leave it away between two halves of one cloth.

## Check it on the model, in this order

1. Four views beside the drawing, same size. What does the eye catch first?
2. Close: chest, belt, back of the head, shoes. Any smear, seam, stray colour?
3. The tones: skin of face, chest and hands under one light must be one skin.
4. Small, as in a game: do the parts still read?
5. In three hard poses, close: the ends inside a bent elbow, knee and waist. They wear the cloth's own tone, no black and no piece of a pattern from elsewhere.
