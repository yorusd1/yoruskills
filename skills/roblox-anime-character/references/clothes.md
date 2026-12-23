# Clothes that are modelled, not painted on

A painted belt looks like a tattoo as soon as he turns. Everything with an edge gets built: collar, belt, cuff, sleeve end, boot top, strap, buckle, lapel. Everything without one gets painted: seams, small folds, patterns.

## Read the numbers off the drawing

`layout.json` says, for each view, where the body's middle lies (`x`, `y` in pixels) and how many pixels a stud is (`k`). So a belt edge at pixel row `v` in the front view is at height `z = (y - v) / k`, and a point at column `u` is at `x = (u - x_front) / k` (in the front view his left is on the right of the picture). Depth comes from the side views. The drawing stands with arms 9 degrees and legs 3.5 degrees out: undo that for limbs, or `views.py --like` shows you a sleeve that sits right in the drawing and wrong on the body.

Write the numbers down in a list before you model: top and bottom of every piece, how far it stands off, which side.

## A build script

It starts from the bare body every time and rebuilds everything, so running it twice changes nothing. Build his left side and mirror it. `C` is the character's folder.

```python
import kit
from kit import tube, band, plate, loop, put, trousers
C = "C:/characters/courier/"
SAND, PLUM, LEATHER, BRASS = (212, 179, 129), (99, 71, 73), (134, 86, 57), (176, 140, 82)      # colours as one sees them, taken from the concept

def both(part, piece, shape, cloth, colour):
    put("Left" + part, piece, shape, cloth, colour)
    put("Right" + part, piece, shape.mirrored(), cloth, colour)

for part, shape in trousers([(-1.0, .03), (-1.4, .045), (-1.87, .04), (-2.2, .03)]).items():    # (height, how far off the leg), from the seat down
    put(part, "trousers", shape, "cloth_plum", PLUM)
put("LowerTorso", "belt", band(loop("LowerTorso", -.735, .045), .22, .05, closed=True), "leather", LEATHER)
put("LowerTorso", "buckle", plate([(-.19, -.89), (.19, -.89), (.19, -.60), (-.19, -.60)], "front", "LowerTorso", .09, .04, .015), "brass", BRASS)
put("UpperTorso", "jacket", tube("UpperTorso", [(-.67, .012), (-.53, .02), (-.52, .06), (-.40, .095), (.4, .06), (.95, .055), (1.06, .03)], top="closed"), "cloth_sand", SAND)      # its hem is at -.52, the cloth goes on under the belt
both("UpperArm", "sleeve", tube("LeftUpperArm", [(.014, .06), (.5, .055), (.94, .05), (1.03, .02)], top="closed", bottom="closed"), "cloth_sand", SAND)
both("LowerArm", "sleeve", tube("LeftLowerArm", [(-.66, .045), (-.3, .06), (.014, .055)], top="joint"), "cloth_sand", SAND)
kit.save(C + "clothes.blend")
```

`python S/run.py C/clothes.py --open C/body.blend`. Every shape of the kit explains its numbers: `python -c "import sys; sys.path.insert(0, 'S'); import kit; help(kit.tube)"`.

## How far things stand off

| Piece | Off the body or off what lies under it |
|---|---|
| Tight shirt, bandage, tights | 0.01 to 0.03 |
| Trousers, jacket, sleeve | 0.02 to 0.04 on a blocky body. On the muscular one 0.11 in front of the chest, 0.05 behind, 0.06 round the upper arm, because the muscles stand out over the block the kit measures from |
| Belt, strap, cuff, collar edge | 0.03 to 0.05 on top of the cloth |
| Edge thickness of any cloth | 0.03 to 0.05, rolled round, never a knife edge |
| Bloused trouser over a shin, puffed sleeve | up to 0.15 at its widest, back to 0.03 where it is tied |
| Cape, coat skirt | hangs free, but starts at the belt or the shoulders, touching |

**Slim wins.** The usual mistake is clothes that are all too thick; the character turns into a barrel. Put depth in three or four chosen places and keep the rest close to the body.

## Shapes

- **A tube is a block with round corners**, not a cylinder: these are block limbs. Round enough to look sewn, square enough to look like Roblox.
- **Folds only where cloth gathers**: over the belt, at the inside of the elbow, behind the knee, above the shoe. Two or three big ones that start wide and run out to a point. Not rings round the leg, not waves all over.
- **Scarf, cowl, a hood that is let down**: `kit.scarf()`, soft rolls that lie over one another (180 triangles; `hang=0.45` for the hood). One upright tube there reads as a bucket.
- **Close every end you can look into**: the inside of a sleeve, a trouser leg, a hood, a skirt needs an inner side. Roblox draws only the outer side of a face; from below an open tube is a hole.
- **No two faces in one place.** Two surfaces that share a plane flicker. Give the upper one at least 0.01.
- **Tapes and cords have a start and an end.** A bandage is one long band that crosses itself, a knot has two ends that hang.

## Moving

Every piece moves with exactly one body part (its name says which), so think about joints first:

- **Sleeve over the elbow**: two tubes. The upper one ends right at the joint, closed (`bottom="closed"`); the lower one gets a round head inside it (`top="joint"`). Closed at every bend. Same for the trouser at the knee and the hip.
- **Trousers at the hip**: the seat belongs to LowerTorso, the legs to the thighs, both reach 0.15 into each other.
- **Jacket at the waist**: the belt belongs to LowerTorso, the jacket to UpperTorso, and that block reaches down to -0.65. So the jacket's cloth goes on under its hem, close to the body, down to -0.67 behind the belt (the first two rows in the example). A jacket that simply stops at its hem shows a strip of bare body in a kick, and no script tells you. `kit.trousers()` covers the round head of the hips inside it; trousers of your own shapes need `kit.waist()` added to the seat.
- **Belt on the muscular body**: his waist is slimmer and the trousers end higher, at -0.50. Lay the belt round that waist, not round the block: `loop((0, 0, .95, .53), -.62, .03)`.
- **Coat skirt**: it covers thighs that swing forward by 100 degrees. Split it: back half and sides stay with LowerTorso, the front half of each side rides on that thigh. The split lies under a fold. Or let the skirt open in front, as most coats in drawings do.
- **Anything between two parts** (a strap across the chest that ends at the hip): it belongs to the part most of it lies on, and its other end tucks under something.

Run `views.py --pose all --holes` after every garment, not once at the end. It names every gap one can look into, and every place where the body comes through its own cloth, with how far and where: move that garment out by that much. A hole found now is a number; found after painting it is a day.

## Armour

Plates are pieces of their own with a real thickness, a bevelled edge (0.02 to 0.03) and the plate below visible in the gap. Big calm planes with one edge that catches light. Straps hold it: draw where each plate hangs. A helmet is a piece over a finished head, so it can come off.

## Triangles

10,000 for the whole character is the maximum, and half of it is a good aim for a blocky one: about 2,000 body and head, 5,000 clothes, 3,000 hair. Build with it in mind: leave the columns round a tube to the kit (about 13), put rows only where something bends, take the kit's lock as it is (21 triangles, so 57 of them are 1,200), and model depth only where the outline shows it; the painted picture carries the rest. `export.py` brings the copy for the game down to the number, but it can't make a good fold out of a wasted one.
