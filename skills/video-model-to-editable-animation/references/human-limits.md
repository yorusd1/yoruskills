# Human limits: every joint, every frame, by default

**The rule.** If a person couldn't hold a pose, the pose is wrong and gets fixed before anyone sees the animation. That
goes for every joint of every body in every frame, for filmed, drawn and hand-keyed motion alike. Nobody has to ask for
it: run [human_limits.py](../scripts/human_limits.py) on every reopened Action by default, before the first preview.

## Why it is on by default

A pose can hit all its marks (fist here, blade there, feet planted) and still have an arm in it that is broken. Nothing
else notices: the hand is where it should be, nothing cuts through the body, no frame jumps. The elbow is on the wrong
side, or the forearm is turned further than a forearm turns.

It then spreads to every other body made from the same motion:

| Body | What the same broken arm looks like |
|---|---|
| a mannequin with a skin | the arm snaps back behind the shoulder, the wrist or the elbow folds the wrong way |
| R15 | the forearm block is wrung against the upper arm, the hand stands across |
| R6 | the arm block spins about its own line |

So look for it on the body that has elbows, knees and wrists, and fix it there.

## Running it

```
blender -b --factory-startup "scene.blend" --python-exit-code 1 -P scripts/human_limits.py -- [--rig NAME]
```

It reads every armature it knows by bone names (Roblox R15, Unreal's mannequins, Mixamo, Blender's human; others with
`--map bones.json`) and prints one line for each stretch that is too far:

```
HUMAN R15: BROKEN right forearm rolled, 94 degrees past its end at 55 (49 to 63)
HUMAN R15: look at left wrist, 12 degrees past its end at 101 (100 to 102)
```

- **look at** from 8 degrees past the end: fine for a moment in something violent, wrong in a pose that is held.
- **BROKEN** from 20 degrees past it, and from 8 where an elbow or a knee folds backwards or too far: those two have no
  give. Exit code 1. On a block body a forearm that leaves its upper arm's plane sideways is only "look at" up to 20.
- `--allow "left wrist:120:128"` lets a stretch through after somebody has looked at it and wants it like that.
- `--step 0.5` also reads between the frames, `--from`, `--to`, `--json out.json`, `--only-print`.

It reads joints the way a doctor would measure them (where does the upper arm point, seen from the chest; how far is it
turned about its own line; how far is the elbow bent and to which side), not as Euler angles of a bone, which mean
something else on every rig.

## How far a trained grown person gets (degrees)

| Joint | Ends |
|---|---|
| upper arm, where it points | 180 up, 60 straight back, about 45 behind the shoulder line at shoulder height, 140 across the chest |
| upper arm, turned about its own line | about 180 from end to end, and where that range lies depends on where the arm points: hanging 80 out and 100 in, straight up 18 out and 120 in |
| elbow | 0 to 148, never backwards, and never sideways |
| forearm, turned | 85 palm down, 92 palm up, from the middle with the thumb up |
| wrist | 75 to the palm, 70 to the back, 25 to the thumb, 40 to the little finger, and less of each when it does two at once |
| hip | thigh 130 up, 30 back, 85 out, 30 across; turned about its own line 50 in, 60 out |
| knee | 0 to 152, never forwards, never sideways |
| foot | toes 38 up, 62 down; 42 to either side of where the knee looks; tipped on its edge 45 with the sole looking in, 25 with it looking out |
| chest against hips | turned 55, bent 85 forward, 35 back, 40 to a side |
| head against chest | turned 80, bent 60 forward, 65 back, 45 to a side |

The numbers are the usual clinical ranges, a little generous, because a fighter is more supple than the average person:
[average ranges of joint movement](https://clik.dva.gov.au/revocation-garp-4/medical-impairment/part-system-specific-assessment/chapter-3-impairment-spine-and-limbs/part-35-ranges-joint-movement/table-351-average-ranges-joint-movements),
[normative values](https://www.physio-pedia.com/Range_of_Motion_Normative_Values),
[joint range of motion study](https://archive.cdc.gov/www_cdc_gov/ncbddd/jointrom/index.html). That the upper arm's turn
depends on where the arm points was measured by [Wang and others](https://www.bohrium.com/paper-details/three-dimensional-modelling-of-the-motion-range-of-axial-rotation-of-the-upper-arm/811103000318705667-4020)
and [Klopcar and others](https://www.ece.uvic.ca/~bctill/papers/mocap/Klopcar_etal_2007.pdf). Two of them are textbook
values without a link here: 60 straight back at the shoulder and 70 back at the wrist. The foot's 45 and 25 on its edge
are taken from the clips below: in 99 of 100 of their frames a foot stays inside 44 and 12.

They were held against 179 professionally made sword clips (22,413 frames): elbows and knees were practically never past
their end, shoulders and hips in under 1 % of the frames, forearms and wrists in 1 to 7 %, mostly for a frame or two in
the fastest part of a swing. That is why a few degrees for a moment are only "look at", and why a broken elbow is always
a fault.

## Fixing it

Never clamp the bone that is reported: the hand then leaves its target and the next joint breaks. The reported joint is
mostly the last one in a chain that starts further in. Go from the middle of the body outward and stop as soon as the
check is quiet:

1. **Hips and chest.** An arm that reaches too far back or across needs the chest turned that way, the chest needs the
   hips, the hips need the feet. This alone cures most of them, and the move gets stronger.
2. **Where the elbow points.** Move its pole. In nearly every fighting pose a bent elbow points down, out or back, never
   up or in towards the body.
3. **The forearm.** What is left of the palm's turn is shared between shoulder and forearm. The forearm alone has no more
   than half a turn in all.
4. **The held thing.** Let the blade or barrel tilt by 10 to 20 degrees. Nobody sees that; everybody sees a broken wrist.
5. **The hand's place**, last, by a few centimetres.

Keep contacts (feet, a second hand on the weapon, the moment of the hit) while doing it, and blend the correction in and
out over several frames. Then make R15 and R6 from the cured motion again and run everything again. Fix the performance,
not one export of it.

If a joint is cured and breaks again because something far away changed, the pose stands on an edge: two arm positions lie
close together, one good and one broken. Don't tune it finer. Give it room: move what is held a few centimetres until the
joint is well inside, then check the whole move once more. A check of only a short stretch can say something else than the
whole, so the whole one has the last word.

## Poses that break most often

- **The end of a back-hand cut.** The hand must not end behind the back with the palm still down. The chest has opened to
  that side, the arm is about in line with the shoulders (at most 20 to 35 degrees behind them), the elbow slightly bent
  and pointing back and down. The forearm has turned: **palm forward, thumb up**. The blade stands up and back at 35 to 45
  degrees, 10 to 20 degrees off the arm's line.
- **The wind-up for a level cut.** The elbow goes back, not up beside the ear with the forearm folded behind the neck.
- **A punch that comes over the shoulder.** The fist travels under the shoulder, past the ribs, on a straight line. An arm
  that folds behind the neck has to whip out in two frames.
- **A guard with the elbows out.** Elbows hang near the ribs.
- **A spinning kick.** The standing foot turns on its ball together with the knee. Hips that turn over a planted foot
  wring the shin.
- **A look over the shoulder.** The chest turns too.
- **A wide lunge on a flat foot.** The further a leg lies out, the more a flat foot is bent sideways at the ankle. Point the
  foot along the lean, or let it rock onto the edge that is down. Turn it back about its own long line, keep that edge where
  it stands and let the ankle and the knee give way.
- **The back foot of a low lunge or a kneel.** It stands on its toes and its sole looks away along the shin. On a block body
  it is easily left standing across the shin, a quarter turn off, because a flat step was simply tipped onto its toes.

## A held weapon and the wrist

A fist around a handle can't point a blade everywhere. With a straight wrist the blade stands about 60 degrees off the
forearm, and the wrist gives that roughly from 20 to 90 degrees. So plan a cut from the hand: the hand leads, the blade
trails and catches up at the hit, and at the end of a back-hand cut it still trails. A blade that has to be in line with
the forearm, or folded back along it, is what breaks wrists.

## First person

The same rule holds for arms without a body. Give each arm a shoulder and an elbow that are never drawn, and check those
arms. Without them forearms come into the picture from above, or cross over each other, and nobody can say why it looks
wrong. Check the finished take too, not only each clip: between two clips the forearm can take the wrong way round.

## R6

An R6 body has no elbows and knees, so the script says "not checked" for it. Check the R15 it is made from. The R6 rule
([rigs.md](rigs.md)) doesn't copy a forearm's turn onto the block, so a cured R15 gives an R6 without a spin.

## Its limits

It knows no muscles and no weight. A pose inside every range can still look weak or stiff, and it doesn't see parts that
cut through each other: that is what the surface check and the grip check are for. Look at the film as well.
