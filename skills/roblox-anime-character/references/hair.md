# Hair, lock by lock

The hair is the first thing people see and the thing that fails most often. Plan at least half of the modelling time for it.

**Measure, don't remember.** Lay the drawing over the head (`match.py`, or the drawing beside `layout.json`) and write one row a lock: root, tip, both edges, length, width. Hair built from memory was wrong each time.

## Three ways it goes wrong

1. **The helmet.** From the front fine, from the side a smooth cap with spikes glued on. Cause: the locks all lie at one depth.
2. **The wig.** A straight line across the forehead, a flat cut at the neck. Cause: locks that end together.
3. **The hedgehog.** Fifty equal spikes, evenly spread. Cause: one lock copied.

## First the silhouette

Take the drawing's hair as one black shape, from the front and from the side. How high does it stand over the skull, how far out at the sides, how far behind? Count the big points. Build those first, as plain locks, and compare the outlines (`match.py`) before a single small lock exists. A character has 6 to 14 big locks; they make the shape.

## A lock

- **A root in the scalp**, 0.03 to 0.08 deep, so no gap shows where it starts.
- **One swell**, widest at a third of its length, thicker there too.
- **One clean point.** Not cut, not round. The last tenth gets thin quickly.
- **One bend, sometimes a second small one**, never a snake. Heavy hair falls, stiff hair stands and only its tip bends.
- A cross-section like a flat lens with a slight ridge along the outside: the ridge catches light and gives the hard two-tone look of a cel.

`kit.lock` takes the curve, the widths and the thickness. Write the locks as a table (root, tip, bend, width), one row a lock: then you can mend row 23 without touching the others.

- **The feet of the locks make the hairline, and they lead away from it.** Only a fringe points into the face. The edge of the dark core never shows: let bare skin go up as high as the forehead is free, and let the core start behind that.
- **A lock whose broad side looks up or down shows as a sliver.** Turn it a quarter round its own line (`twist`, or another `out`).
- **Shaved sides are no locks**: one thin skin in the hair's dark tone with a jagged edge, short strokes painted on the way the hair grows.

## The script

`S/hairdo.py` gives you a whole head of hair to start from: a full core over the skull and 50 to 60 locks in rows over it. Start with the nearest of `short`, `spiky` and `long`, then change it row by row until it is the drawing's hair.

```python
import kit, hairdo
C, HAIR, DARK = "C:/characters/courier/", (201, 116, 73), (172, 92, 58)      # DARK shows between the locks: about 85 percent of the main tone
rows = hairdo.rows("short", seed=3, round=.7, height=1)                     # another seed: the same cut, other locks; round and height shape the crown
gone = {"stray_00", "fringe_05"}                                            # what the drawing doesn't have; for a lock taken out of the crown put another in its place
rows = [r for r in rows if r["name"] not in gone]
rows += [                                                                   # what it has: its big points, one line each
    hairdo.over("wing", 100, 2.02, .34, .42, sway=-12, rise=.16),           # from the whorl over the edge: where round the head (0 front, 90 his left), the tip's height, how far it stands off, width
    hairdo.lay("temple", 66, 1.95, 1.18, .03, .06, .26),                    # lying on the head: where, root height, tip height, how far root and tip stand off, width
    dict(name="crest_a", points=[(0, -.1, 2.3), (.02, -.2, 2.6), (.14, -.24, 2.8), (.36, -.2, 2.9)], width=.36, thick=.15, out=(-.6, -1, .3)),      # or any curve you like;
    dict(name="crest_b", points=[(-.1, 0, 2.3), (-.18, 0, 2.55), (-.22, .04, 2.7), (-.2, .1, 2.86)], width=.32, thick=.14, out=(-.8, -1, .2)),      # out: which way its ridge looks
]
hairdo.put_all(rows, hair=HAIR, dark=DARK)
kit.save(C + "character.blend")
```

`python S/run.py C/hair.py --open C/clothes.blend`. `hairdo.rows` gives plain points: `r["points"][3]` is a lock's tip, so a loop can lift, shorten or turn a whole row at once. The starter is nobody's hair yet. It becomes his when the outline has the drawing's big points, in all four views.

## A strap, a headband, goggles, a hat

Hair that stands off the head buries a strap. Before `put_all`, press the locks flat where it sits: `rows = hairdo.press(rows, 1.95)`, or with a slope, high in front and low behind: `hairdo.press(rows, lambda y: 1.95 - 0.2 * y)`. Then put the band about 0.08 off the head. Let some locks of the crown end on it and some fall over it, or it looks painted on. Under a hat leave out every `top_` lock and keep fringe, sides and nape: they come out below the rim.

## Order

1. **The core**: a full shape 0.03 to 0.05 over the skull in the hair's deep tone (`hairdo.core`). What shows between two locks is then shade, never skin. Without it locks look like leaves stuck on a bald head.
2. **The big locks**, from the drawing, in all four views.
3. **The middle ones**: two or three between every two big ones, half as long, rooted a little higher or lower, turned a few degrees. They cover the big ones' roots like tiles on a roof, from the neck upward.
   Neighbours overlap by a third of their width; the row above covers the roots of the row below.
4. **The small ones**: at the forehead, temples, before the ears, at the nape. Thin, short, all of different length.
5. **The strays**: three to six thin ones that leave the shape.

Rows on both sides, but never mirrored exactly: turn, shorten and shift one side a little.

## Few triangles

Hair gets about half of a blocky character's 5,000 triangles (2,000 to 3,200) and a third of a muscular one's 10,000. That is 60 to 120 locks.

- **Give the rows to the locks people see.** The ones that make the outline and the ones round the face get the most, 5 to 7. Those in the middle of the back get 3.
- **A lock with few rows looks soft as long as its light is soft.** `kit.lock` is a leaf of three lines, left edge, ridge, right edge, with the light of a rounder lock on it. A flat light of its own shows every facet.
- **The under side only where it is seen** (`under=False` for a lock that lies on others). The 8 to 20 big ones that stand off need one: without it the sky comes in between them and the locks behind, as soon as you look from the side.
- Better sixty good ones than a hundred and sixty splinters.

## The edges

- **Forehead**: pointed locks of different length fall into the face; skin shows between them. The scalp's edge hides behind them.
- **Temples and before the ear**: two or three long points. This is what turns a wig into his own hair.
- **Nape**: the same, shorter. Never one line.
- **Under the hair**, seen from below: locks have an underside.

## By type

- **Short and messy**: small locks in patches with a common direction, a whirl at the crown, tips up and to the side.
- **Spiky and standing**: few, big, tall. The big ones lean, no two at the same angle. Fill between them low down only, or it closes to a block.
- **Long and falling**: long S-shaped locks in three layers; the outermost stop at different heights. The back needs as much care as the front. It belongs to the head: long hair goes through a raised shoulder, so keep it behind the arms or end it above them.
- **Swept back or wet**: locks lie close, long and parallel-ish, with height only at the front edge; the hairline is what matters.
- **Tied**: all locks run toward the band and end under it; the tail is a second, separate head of hair.
- **Beard, fur, feathers**: same locks, smaller, in rows like tiles.

## Look at it like this

`views.py --holes` looks at the head from 72 sides and names every gap where bare skin or sky shows through. Skin: none may stay. Then count by eye the tips that poke out of other locks: three at most.

Now look yourself: eight sides, plain grey, one light from the side (`views.py --turn 8 --mode clay`). Then only the outline, black. Then from above and from a bit below. Ask at every picture: is there a bald gap, a straight line, a row of equal teeth, a lock that floats? The view from behind and above is where nobody looked before you.

**Players may wear their own head under it.** Roblox's block head is round: between two edges a flat face of your own lies up to 0.045 inside it, and what lies on yours sinks into theirs and shows in streaks. A shaved side, a nape or a tight lock gets a column of points at least every 28 degrees and stands 0.013 to 0.02 off the round head. The grey body of this skill wears that head already.

## Paint

One flat main tone, a hard-edged darker side, a lighter plane along the ridge, a few thin lines from the root. The deepest tone goes to the roots, where locks lie on each other. White hair is not white: main tone about 90 percent, shade in a cool grey-blue, or it burns out in the game's light. Black hair is not black: a dark blue or brown, or all form disappears.
