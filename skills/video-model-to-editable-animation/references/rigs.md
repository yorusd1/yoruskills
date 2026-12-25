# Reading motion by rig

For every armed rig follow [the fixed hand grip procedure](weapons.md). Calibrate each body and hand separately. Preserve the same grip through every pose, crossfade and loop.

## Realistic articulated body

Start from the dressed skeleton's rest matrices and native units. Separate pelvis translation, spine twist, clavicle motion and head intent. Determine foot contacts and the facing direction before resolving the poles. Move the shoulder girdle with reach. Give the hands and the loose clothing their own small follow-through only when the source supports it. Inspect the cuff against the hand and inspect the jacket behind each arm. Check skin deformation and fast turns in profile. Twenty screen landmarks cannot determine every finger, twist bone or depth channel on a 65-bone rig. Record the reconstruction assumptions and review any hidden stretch for discontinuity.

## R15

Map root and upper and lower torso separately. Use the actual rest axes through upper arm, forearm, hand, thigh, shin and foot. Check elbows and knees against the source planes, keep poles continuous across a straight limb and use the shoes' actual heel, ball and toe. Match forward reach and hand height at both reversals. Preserve the contact order when changing the length of a stride. Verify the new speed against distance per repeated cycle. Confirm the first pose and velocity on both sides of the join.

## R6

A limb is one stiff block, so every bend you see comes from where its **top** goes. The tops of the arms and legs are the elbows and knees.

| In the reference | The block |
|---|---|
| a joint is only slightly bent | it stays straight and its top stays at the joint |
| the elbow bends further | its top goes down and back |
| the elbow straightens | it goes back up, and forward past the shoulder |
| the knee bends and lifts | its top goes forward and up |
| the knees bend in a crouch | the tops go forward and the torso comes down |

### Work it out from a finished R15

Fit the reference to the R15 (or another jointed body) first and take the R6 from that. [r6_follow.py](../scripts/r6_follow.py) does it on a saved scene with both armatures and writes a new action:

`blender -b "move.blend" --python-exit-code 1 -P scripts/r6_follow.py -- "move - R6.blend" --much 0.8 --straight 35,45`

1. Leave a slightly bent limb straight. Up to 35 degrees at the elbow and 45 at the knee the block lies along the line from shoulder to hand (hip to sole) and its top doesn't move.
2. Move the top with every degree beyond that. Its goal is where it would stand in fully for the joint: far end at the R15's hand or sole, block along the forearm or shin. At 110 degrees (elbow) and 115 (knee) it has gone 80 percent of that way (`--much`).
3. Let the fist or foot go further out by what the top doesn't go back, at most 0.55 studs. A straight arm reaches on past the hand by `--over 0.35`. A sole on the floor stays where it is. With both hands on one weapon use `--both-hands`, or the grips change their distance.
4. Raise the body until slightly bent legs are nearly straight under it.
5. Don't copy the forearm's turn about its own line. Carry the block along with the limb's direction, or it spins during a fast punch.
6. Where blocks sit in each other, turn the limb a little about its own hand or sole (arm 48 degrees at most, leg 16), shared out over neighbouring frames. Keep every corner over the floor. When a hand ends up inside a lifted thigh, raise the whole arm first (0.45 studs at most).
7. Close gaps: no limb hangs more than about 0.08 studs off the torso.
8. Put every standing foot on the floor. On its toes the R15's heel is up, and a block that ends at the middle of that sole hangs. Send the block straight down until its lowest corner touches, let go as the foot rises, and keep its top within 0.17 studs of the torso (`--hip-gap`). Where the leg is still too short the body sinks, 0.25 studs at most.
9. Keep every block's front where the R15's knee or elbow points. A bare block looks the same after a quarter turn, a block with a shoe or a sleeve on it doesn't. Look at it on a dressed body, or paint one side of the block.

A fixed percentage of the way to the elbow or knee doesn't do this. It is there already at a slight bend, so a guard looks no more bent than a hanging arm, and at 80 to 100 percent the block aims from the elbow with twice the forearm's length, so the hand flies up to a stud past its place.

A weapon on an R6 needs one more freedom. The block has no wrist, so a rifle that is locked to it swings with the forearm. Keep the grip at one spot of the block and let the weapon turn about that spot, like a wrist (rotation keys only). On the jointed bodies keep one constant hand-to-weapon transform as in [the fixed hand grip procedure](weapons.md).

### Read it straight off footage

1. Aim the block's long axis like the filmed forearm or shin when visible. On a rigid reference use garment direction, hand and shoe outlines, contacts and adjacent frames as evidence. Label inferred elbows and knees. Never claim measured hinge angles from an unarticulated block.
2. Measure the true top center in the part's rest frame. Let M be its evaluated world matrix, T the torso world matrix and p the local top point. Compute the current top in torso space as `inverse(T) @ M @ p`. Subtract the top measured the same way at rest. Use homogeneous points. If the character faces local −Y and Z is up, forward is minus the Y difference and down is minus the Z difference. Check conventions on the neutral actor first.
3. To key a desired top in torso coordinates solve the part origin as `desired_top - relative_rotation_scale @ local_top`. Convert the resulting transform into the rig's pose basis with its parent and bone rest transforms. A key on an offset pivot can leave the rotated top stationary. Verify the result on reopened matrices.
4. Trace each path through the return, with no fixed offset during a large swing. Follow observed torso lean and shoulder turn. Seat the head on the torso. Use the approved travel budget and record any change. Check displacement magnitudes and signed forward lead in both torso space and side view, especially under deep torso pitch.
5. Compare the sleeve and trouser outlines over the same video frame. Compare block angle, hand reach and height, passing knee lead, toe direction and which surface touches the ground. A stationary top, a persistent gap, a clipped torso, a sudden reversal or visible planted slide warrants another pass. Check several window lengths and fractional frames. A numerical stall threshold is a screening test. Small swings and off-axis motion can still look stiff.
