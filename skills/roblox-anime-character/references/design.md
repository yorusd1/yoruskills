# From a picture to a drawing of your own

## 1. Turn the picture into words

Look at it at full size and write `C/brief.md`. Words only, no names. Example (an invented picture, 60 percent):

```text
KIND OF HERO   a wandering monk who fights with bare hands, about thirty
MOOD           calm, tired of fighting, dangerous
HAIR           silver; one big swept-back shape, twice as high as the face, eight to ten thick pointed locks blown to his left
FACE           narrow, slanted eyes, heavy brows, thin mouth
CLOTHES        bare chest and arms; wide orange trousers tied at the shin; violet sash; bandage on the left forearm; straw sandals
SKIN SHOWN     chest, belly, arms: yes. Legs: no
COLOURS        orange, violet, silver, warm light skin
HOW IT'S DRAWN thin even ink lines, two flat tones a colour with a hard edge between them, large quiet planes

PERCENT        60
STAYS          mood, kind of hero, family of colours, kind of clothes and how much skin they show
OURS           hair (a long knot instead of spikes), face, every pattern and symbol, trims, fastenings, accessories, the name
```

Read the hair as a black silhouette first: how high against the face, which way it leans, how many big points. That silhouette is what people recognise, and it is the first thing that goes wrong.

At 70 and more, look also at **how** it is drawn, because "anime style" says nothing: are the lines thin or thick, even or tapering? One shade tone or two? Is the shade's edge hard? Are eyes round, narrow, angular? Is the skin plain or full of short strokes? Write that down as a recipe, never as the name of a show or an artist.

## 2. Make the layout, sketch over it

`body.py` draws the grey block body in four views: front, his left side, back, his right side, one scale, one ground line. The image model draws **over** it, so the figure comes back with Roblox's proportions. Without it you get a tall, slim person who fits no block.

If you can, block the character in first with flat shapes: hair as one silhouette, clothes as plain colour areas, straps as bars, all four views. Ten minutes of flat shapes save a whole second picture, because now left and right, heights and amounts are fixed. Draw them with Pillow straight into the layout (its `layout.json` says where a place in studs lies in the picture).

## 3. The request

Send the layout as the first picture. A second picture only when it is your own (your first try, "keep the cut of the clothes from it"). Never the reference.

Fill this in. Every line of it is there because leaving it out went wrong once:

```text
The first picture is a layout of our own model: one toy-like block figure, shown four times at one size on one ground line: from the front, from his left side, from behind and from his right side. It fixes the four views, the pose, the proportions and the build of the body, nothing else. Design his hair, face and clothes on this body and paint the finished character sheet over it: the same four views of one man, drawn by hand as clean anime cels.

Who he is: [one or two sentences: age, what he does, his temper].

What stays exactly as it is:
The wide picture with its plain light ground. The four views at their places and at their size, the soles on one line, the arms a little away from the body, the legs a little apart, the head straight.
The proportions of the block body: broad chest, thick arms and legs, plain block hands without fingers, the wide head with soft corners that sits low on the shoulders. Do not make him slimmer, taller or more human, and do not give him a neck, fingers or toes.
[Muscular body with bare skin:] The build of the bare body wherever it shows: every muscle keeps its place and its size.
How things sit on him: close to this body, following its round forms. Cloth is thick and soft, every edge is rolled and shows its thickness, folds are few, big and curved. Every thing is one clear shape with a beginning and an end that a modeller can build, and it is the same thing in every view.
Left and right are always his own: in the front view his left is on the right of the picture.

What you design and paint, piece by piece:
Hair. [colour; the silhouette: how high against the face, which way; how many big locks; what happens at the forehead, at the temples, behind and at the nape.] Thick, pointed locks in three sizes, no two alike; each grows from the scalp, swells and ends in one clean point; no bare scalp shows from any side. The head has no ears: where they would be, the locks before and behind the temple lie over smooth skin.
Face. [eyes, brows, nose, mouth, look. Say shapes: "the upper edge is one heavy black stroke that slopes down to the nose".]
[Bare skin. Its tone, matte; one flat darker shade under each muscle with a clean edge; no veins, no hair, no shine. The chest is plain, as on a toy figure.]
[Each garment from top to bottom: what it is, material, colour, how it is cut, how it closes, where it ends, on which side.]

How it is drawn: [line: thin or thick, even or tapering. Tones: one flat main tone and one flat shade with a hard, cut edge. Folds. Hair light. Eyes.] The light comes from above and is the same in all four views.

It is one design. Every seam, edge, band and fold that shows in two views sits at the same height in both. He is a new figure of ours, not a known one.

Leave out: [what the reference has and yours must not], any emblem, number or letter, a weapon, fingers, ears, shine, glow, a shadow on the ground, scenery, other figures, a fifth view, close-ups, colour samples, arrows, a frame, the look of clay or of a 3D render. No text, no logos, no watermark. No blood, gore, skulls or bones.
```

Ask for the layout's own aspect ratio (21:9 for the standard one) at the largest size, 4K when the model has it: every stitch you want to build must be readable. Keep the picture in the size it comes back in (often a little larger than the layout, with the same shape) as `C/concept.png`; the scripts scale it themselves. A picture with another shape than the layout can't be measured: ask again with the right aspect ratio.

Ears come back even when they are on the leave-out list, because a head without them looks unfinished to a painter. That is why the hair line says what is there instead. If they come anyway and hair or a band covers most of them, leave them out of the model and don't pay for another picture.

## 4. Judge it before you build

1. **Registered?** `match.py` with the grey body's own picture, or lay both over each other: soles on one line, shoulders at the same height, nothing slimmer. A view that sits off by a little can be moved into place; a figure with other proportions can't be used.
2. **One design?** Go through the pieces and find each in every view: same height, same side, same number. Where the views disagree, decide once and note it (`front wins, then the back`).
3. **His left is his left.** The bandage on his left arm is on the picture's right in front and on its left behind.
4. **Can it be built?** Every thing has a beginning and an end. A strap that vanishes under nothing will vanish in the model too.
5. **Is it new?** Look at the outline and the face as a stranger. If a name comes to mind, change the hair's shape or the face, not only a colour.
6. **Is it harmless?** No blood, bones, crosses worn as pendants, nothing that reads as a body part in plain black outline. Roblox's moderation is strict.

Then show it to the person. Changes are cheap now.
