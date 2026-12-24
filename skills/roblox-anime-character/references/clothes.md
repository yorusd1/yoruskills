# Clothes that are modelled, not painted on

A painted belt looks like a tattoo as soon as he turns. Everything with an edge gets built: collar, belt, cuff, sleeve end, boot top, strap, buckle, lapel. Everything without one gets painted: seams, small folds, patterns.

## Read the numbers off the drawing

`layout.json` says, for each view, where the body's middle lies (`x`, `y` in pixels) and how many pixels a stud is (`k`). So a belt edge at pixel row `v` in the front view is at height `z = (y - v) / k`, and a point at column `u` is at `x = (u - x_front) / k` (in the front view his left is on the right of the picture). Depth comes from the side views. The drawing stands with arms 9 degrees and legs 3.5 degrees out: undo that for limbs, or `views.py --like` shows you a sleeve that sits right in the drawing and wrong on the body.

Write the numbers down in a list before you model: top and bottom of every piece, how far it stands off, which side.

## A build script

It starts from the bare body every time and rebuilds everything, so running it twice changes nothing. Build his left side and mirror it. `C` is the character's folder.

```python
import kit
from kit import tube, band, plate, loop, put, sleeves, trousers
C = "C:/characters/courier/"
SAND, PLUM, LEATHER, BRASS, RUBBER = (212, 179, 129), (99, 71, 73), (134, 86, 57), (176, 140, 82), (58, 50, 52)      # colours as one sees them, taken from the concept

def both(part, piece, shape, cloth, colour):
    put("Left" + part, piece, shape, cloth, colour)
    put("Right" + part, piece, shape.mirrored(), cloth, colour)

for part, shape in trousers([(-1.0, .02), (-1.4, .03), (-1.87, .025), (-2.2, .08), (-2.4, .06)]).items():    # (height, how far off the leg), from the seat down
    put(part, "trousers", shape, "cloth_plum", PLUM)
both("LowerLeg", "boot", tube("LeftLowerLeg", [(kit.ANKLE, .03), (-2.3, .03)], bottom="closed"), "leather", LEATHER)      # the shaft: no lower than ANKLE
both("Foot", "boot", kit.shoe(shin=.03), "leather", LEATHER)                                                             # the shoe: its round head turns inside the shaft
both("Foot", "sole", tube("LeftFoot", [(-3.0, .045, .15, .045), (-2.9, .045, .15, .045)], top="closed", bottom="closed"), "rubber", RUBBER)
put("LowerTorso", "belt", band(loop("LowerTorso", -.735, .03), .22, .045, closed=True), "leather", LEATHER)
put("LowerTorso", "buckle", plate([(-.19, -.89), (.19, -.89), (.19, -.60), (-.19, -.60)], "front", "LowerTorso", .09, .04, .015), "brass", BRASS)
put("UpperTorso", "jacket", tube("UpperTorso", [(-.67, .012), (-.53, .02), (-.52, .05), (-.40, .07), (.4, .03), (.95, .025), (1.06, .012)], top="closed", bottom="closed"), "cloth_sand", SAND)      # its hem is at -.52, the cloth goes on under the belt and is closed there
for part, shape in sleeves([(-.66, .02), (-.3, .028), (.5, .025), (.94, .02), (1.03, .01)]).items():         # from the cuff up to the shoulder; it cuts them at the elbow
    put(part, "sleeve", shape, "cloth_sand", SAND)
both("LowerArm", "cuff", band(loop("LeftLowerArm", -.55, .035), .2, .035, closed=True), "cloth_sand", SAND)
kit.save(C + "clothes.blend")
```

`python S/run.py C/clothes.py --open C/body.blend`. Every shape of the kit explains its numbers: `python -c "import sys; sys.path.insert(0, 'S'); import kit; help(kit.tube)"`.

## How far things stand off

| Piece | Off the body or off what lies under it |
|---|---|
| Two layers of different cloth, anywhere | 0.007 at the least, or the edge between them flickers (only the two halves of one sleeve or trouser leg lie closer, see Moving) |
| Tight shirt, bandage, tights | 0.02, with `shirt()` and `tight()` below |
| Trousers, jacket, sleeve | 0.02 to 0.04 on a blocky body. On the muscular one a `tube()` wants 0.11 in front of the chest, 0.05 behind and 0.06 round the upper arm, because the muscles stand out over the block it measures from |
| Belt, strap, cuff, collar edge | 0.03 to 0.05 on top of the cloth |
| Edge thickness of any cloth | 0.03 to 0.05, rolled round, never a knife edge |
| Bloused trouser over a shin, puffed sleeve | up to 0.15 at its widest, back to 0.03 where it is tied |
| Cape, coat skirt | hangs free, but starts at the belt or the shoulders, touching |

**Slim wins.** The usual mistake is clothes that are all too thick; the character turns into a barrel. Put depth in three or four chosen places and keep the rest close to the body.

**Thin things are paint.** A trim, a seam or a stripe that stands off by less than about 0.04 isn't seen as depth in a game. Paint it on the piece below: that saves more triangles than any reducer.

## Shapes

- **A tight shirt on the muscular body is `kit.shirt()`**: the body's own skin, 0.02 further out, its grooves bridged like stretched cloth and its sleeves ended with an edge. A `tube()` there buries the chest, and then he may as well be blocky. `for part, shape in shirt(sleeve=.30).items(): put(part, "shirt", shape, "cloth_navy", NAVY)`; `sleeve=-.6` makes them long, `None` leaves them out. `tight("LeftLowerArm", low=-.6, high=-.2)` does the same for one part: a bandage, a sleeve guard, tights.
- **A tube is a block with round corners**, not a cylinder: these are block limbs. Round enough to look sewn, square enough to look like Roblox.
- **Folds only where cloth gathers**: over the belt, at the inside of the elbow, behind the knee, above the shoe. Two or three big ones that start wide and run out to a point. Not rings round the leg, not waves all over.
- **Scarf, cowl, a hood that is let down**: `kit.scarf()`, soft rolls that lie over one another (180 triangles; `hang=0.45` for the hood). One upright tube there reads as a bucket.
- **Close every end you can look into**: the inside of a sleeve, a trouser leg, a hood, a skirt needs an inner side. Roblox draws only the outer side of a face; from below an open tube is a hole.
- **No two faces in one place.** Two surfaces that share a plane flicker: a strap on a coat, a boot in its sole, a trouser seat on the bare hips. `--holes` names them.
- **Every inside that opens only in a bend wears the cloth's own colour**, not black: the floor of the seat, the bent knee, the elbow, the inner side of a belt. Dark looks like depth on a still picture and like a slit as soon as he moves.
- **Tapes and cords have a start and an end.** A bandage is one long band that crosses itself, a knot has two ends that hang.

## Moving

Every piece moves with exactly one body part (its name says which), so think about joints first:

- **Sleeve over the elbow**: two tubes, cut in the same row. The upper one ends right at the joint, closed; the lower one gets a round head inside it. Closed at every bend. `kit.sleeves()` and `kit.trousers()` do it; for a limb of your own shapes take `kit.halves()`.
- **The two halves are never equally broad.** Straight they only meet; bent, their flat sides slide over each other, and where they lie in one plane the game flickers. No still picture shows it. From the joint on let both run dead straight at the sides for half a stud, the lower half 0.004 inside the upper one. More than 0.008 throws a line across a light cloth.
- **Trousers at the hip**: the seat belongs to LowerTorso, the legs to the thighs, both reach 0.15 into each other.
- **Jacket at the waist**: the belt belongs to LowerTorso, the jacket to UpperTorso, and that block reaches down to -0.65. So the jacket's cloth goes on under its hem, close to the body, down to -0.67 behind the belt (the first two rows in the example). A jacket that simply stops at its hem shows a strip of bare body in a kick or a twist (`--holes` calls it "bare"). `kit.trousers()` covers the round head of the hips inside it; trousers of your own shapes need `kit.waist()` added to the seat.
- **Belt, wrap, bracer on the muscular body**: his waist and forearms are slimmer than the block, and a band laid round the block stands off at the corners. Say how high the band is, and its line follows what is really there, muscles and cloth: `band(loop("LeftLowerArm", -.5, .015, high=.34), .34, .03, closed=True)`. Put it on after what lies under it. His trousers end higher, at -0.50.
- **Coat skirt**: it covers thighs that swing forward by 100 degrees. Split it (`kit.hip_split`): back half and sides stay with LowerTorso, the front half of each side rides on that thigh. The split lies under a fold. Or let the skirt open in front, as most coats in drawings do. Both halves wear the same painting, and nothing with an edge (a slit's end, a button, a border) lies within 0.07 above and 0.10 below the hip, so nobody sees where one ends.
- **What hangs over a hip in two halves laps.** A sash end, a shirt under a belt: the upper half hangs about 0.05 over the lower one, just in front of it. Meeting edge to edge they open into a dark wedge as soon as his feet stand apart. And split a hanging end right under its knot or belt, never in its middle: there it looks sawn in two.
- **A belt over a coat that widens** follows the coat's side, row by row. Laid straight round the body it dives into the cloth under the arms.
- **Shoes and boots**: take `kit.shoe()`. A round head comes out of its top and turns inside the shaft or the trouser leg, as in an elbow; without it every step opens a gap over the heel. What comes down the shin ends at `kit.ANKLE` (-2.66), closed: lower down its corner comes out through the sole as soon as the foot bends. The bare shin is shortened by itself.
- **The back of a high collar** needs one more row at half height: the head is deeper than the chest, and with his head up the nape comes out through a straight wall.
- **Anything between two parts** (a strap across the chest that ends at the hip): it belongs to the part most of it lies on, and its other end tucks under something.

Run `views.py --pose all --holes` after every garment, not once at the end. It names every gap one can look into, every strip of skin that comes out between two clothed parts, every pair of pieces that would flicker, and every place where the body comes through its own cloth, with how far and where: move that garment by that much. A hole found now is a number; found after painting it is a day.

Then look yourself, close up: knees, heels, hips, shoes. From the floor upward once (between a hem and what is worn below it a line of sky is easily left, and in a jump everybody sees it). A deep crouch from behind (the thighs' outer corners like to come out over the belt). Feet a little apart, not at attention. Twelve finished ones bend without a hole as far as elbow 126, knee 140, hip 138 degrees.

## Armour

Plates are pieces of their own with a real thickness, a bevelled edge (0.02 to 0.03) and the plate below visible in the gap. Big calm planes with one edge that catches light. Straps hold it: draw where each plate hangs. A helmet is a piece over a finished head, so it can come off.

## Triangles

5,000 for a blocky character and 10,000 for a muscular one, everything counted; the main page says what hair, body and clothes took of it. At that size only what changes the outline is built: collar, cuff, belt, skirt, sole, shoulder plate. The painted picture carries the rest. Leave the columns round a tube to the kit (about 13), put rows only where something bends, and take its lock as it is (21 triangles).

Count while you build, not at the end. Never ask a reducer for more than about half. A coat and a sash brought down from 65,700 triangles for the whole character to 4,900 held their shape; the hair came out as hard chips. All eighteen characters this skill grew from were then built again at the limit from the first row, and at the size a game shows they look like the big ones.
