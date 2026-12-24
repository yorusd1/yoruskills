# Key frames from an image model

Use this when there is no footage and the move is new: an image model draws the key poses of the move on one sheet, you put them on the rig, and you key everything between them by hand. A sheet gives strong poses. It gives no time, no in-betweens and no depth.

## What it is good for

Measured with one image model on three fighting moves (bare hands, sword, rifle), 44 drawn cells of a realistic grey mannequin:

| Asked for | What came back |
|---|---|
| Eight to twelve different key poses of one move, realistic mannequin | All 24 cells usable for bare hands and sword, 13 of 20 for the rifle. After fitting, the drawn joints lay on average 0.2 to 1.2% of the body's height from a pose the body can really take. Colours sat on the right limbs |
| A certain leg in front, lifted or kicking | Not reliable: in 11 of the 24 fighting cells the other leg did what was asked, in 2 of the 20 rifle cells. Take the drawing as it is and write your move to it |
| The same on a block body | 7 of 12 cells unusable: legs mixed up, arms sunk in the chest. Draw the realistic body and drive the block body from it |
| In-betweens, drawn into empty cells between two poses | About half usable. Some copy a neighbour, some use the wrong arm |
| A whole punch in sixteen small steps | The hips never turn and the fist jumps from 20% to 52% of its way in one step. Stiff when played |
| The same moments again from the front | Joint heights agree, but the camera only goes 30 to 50 degrees round and arms change sides. Not a second camera |
| Taking a magazine out and putting a new one in | Arms swapped, an invented pouch, once three arms. Key it by hand |

So: key poses from the model, few of them (8 to 16 a move), and everything between by hand.

## 1. Make the pictures it works from

1. Render the empty or dressed body from a locked camera without perspective: neutral, front, three-quarter and side, on a plain light background. Tint the body's left limbs aqua and its right limbs amber. Without the tint sides get swapped.
2. Lay coloured joint points on top, joined by thin lines, with a dark ring round each point: pearl for head, neck, chest, waist and hips, aqua for the left limbs, amber for the right. Mark shoulder, elbow, wrist, hand, hip, knee, ankle and toe. Keep the points about 1/50 of the body's height across, so a script finds them again.
3. For a weapon add one picture of the body holding it correctly, with two or three pink points on the weapon (pommel, guard and tip of a sword; butt, sight and muzzle of a rifle). Pink stays clear of the aqua limbs.
4. Save the camera and every joint's place beside each picture. Send only pictures you may send.

## 2. Ask for one sheet

- One picture with a grid, four columns by two or three rows. Bigger cells beat more cells. 2K was enough for eight cells, 4K for twelve.
- Say once: side view, no perspective, same body, same size, same ground line in every cell, coloured points and thin lines on every joint, light background, no text.
- Then number the moments in reading order and describe each by what the body does, not by the name of a technique: which foot is in front, what carries the weight, how high the hips are, where chest and head look, what each hand does, which way the blade or barrel points. One or two sentences each.
- Ask for big, clear, different poses. Neighbouring cells drift towards each other when their words are alike.
- Say the price first, send once, and keep the request, the answer and the charge beside the picture.

## 3. Read the sheet

`python scripts/read_key_sheet.py sheet.png 4 3` (with `--weapon` when something is held) finds the points by colour, follows the lines between them and names the joints. It writes `sheet.points.json` and `sheet.read.jpg`, a picture of the reading. **Look at that picture.** Points that are hidden behind the body, doubled or on the wrong limb are corrected in `sheet.fix.json` and the script run again. Expect to correct more than one point in about a third of the cells.

## 4. Put each drawing on the rig

The drawing's limbs are nearly right, never exactly. Don't copy the points. Find the pose of the real rig, with its real limb lengths, whose joints come nearest.

1. One picture says nothing about depth. Give every cell a rough start: which way hips and chest look, which foot is nearer, roughly where each hand is.
2. [lift_points.py](../scripts/lift_points.py) turns points and true limb lengths into joints in space: a limb that looks shorter than it is points towards or away from the camera, and you say which. It lists every joint where that choice matters. With the choices right it came within 2 to 3% of the body's height of a full solve on two sheets, and up to 12% for a single hand or toe. So use it as the start: aim the rig's own arms and legs at it, put both hands where they hold the weapon, then correct by the overlay.
3. Lay the posed rig over the drawing and look. A miss under 1.5% of the body's height is as good as the drawings are. A single joint far off is usually a hidden point or a hand the model drew off the weapon: trust the weapon, not the hand.
4. Sizes drift between cells by 4 to 8%. Let every cell have its own scale.

## 5. Turn poses into a move

1. **Feet first.** Two cells rarely agree on where a standing foot is: 0.05 to 0.15 of the body's height apart is normal. Decide for every contact one spot and one direction, and pose the legs of all its cells to it. Then the feet can't slide.
2. **Then time.** Take it from studied footage, not from the sheet. At 60 frames a second: a light punch 6 to 9 to wind up and 4 to 6 to strike, a kick 10 to 16 and 6 to 10, a sword cut 8 to 14 and 6 to 9, then 12 to 24 frames of an end pose that keeps drifting.
3. **Then what lies between, by hand.** Wind-ups, the passing positions, the overshoot after a hit, the drift of a held pose, the settle. Hips lead, then chest, shoulder, elbow, hand, and the weapon's tip last. A jump rises and falls as gravity says.
4. **A fist flies, it doesn't fold.** Between the drawn wind-up and the drawn hit an arm breaks easily: written against a chest that turns fast, the fist runs over the shoulder, folds behind the neck and whips out at the end. Write a striking hand's way in the world instead, from the shoulder: down past the hip, under the shoulder, straight at the target. The bend only opens on the way (112, 91, 73, 48, 12 degrees in the last seven frames of a flying punch), and the arm goes back the way it came.
5. **No joint past its end.** An image model draws arms that no shoulder can hold, and a hand that hits its mark hides it. Run [human_limits.py](../scripts/human_limits.py) on the posed keys before you write anything between them, and on the finished move again ([human limits](human-limits.md)). Look above all at the end of a back-hand cut, at elbows that swing through while the arm is folded, and at hands that pass within a third of an arm's length of their own shoulder.
6. **Block bodies get their own arms.** An arm a stud thick doesn't fit where a mannequin's arm does. Keep the same keys, hips and feet, and look for hands and elbows that leave the chest and head free.
7. Work an R6 out from the finished R15: [rigs](rigs.md).
8. **Write each step as one curve**, from the frame the foot leaves the floor to the frame it lands, with the foot's real speed at both ends. "On the floor", then "in the air", then "on the floor" as three separate pieces jerks at both joins, even when every joint is inside its range. Measure it: how far thigh, shin and foot turn from one frame to the next. A foot has to leave the floor before its leg gets overlong, and the knee of a trailing leg needs a direction of its own (down and forward) or it flips.
9. **Pose steps the way a person takes them.** A turn goes over the front foot while the back leg swings round behind; a passing leg folds under the hips and goes by in its own lane, the foot just over the floor. A leg that has to pass through the other one gets thrown aside by any clean-up that keeps limbs apart, and jumps.
10. **Look at the finished motion on every body.** The same step is longer for a body with shorter legs: compare each standing leg's length with the way it has to reach, or the foot hangs in the air there and nowhere else. A block body leans less over its thick thighs and stands a little higher in deep poses; keep its hand and blade where they were in the world.

## 6. Check

The same checks as for footage: [human limits](human-limits.md) first, then [anatomy](anatomy.md), [grips](weapons.md), [continuity](continuity-check.md), Keyframe Coach on the reopened file, and films from two sides. Measure every pair of body parts against each other on every frame. Compare the motion with its own sheet once more at the end: the drawn poses should still be there.
