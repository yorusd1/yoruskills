# Reading motion by rig

For every armed rig follow [the fixed hand grip procedure](weapons.md). Calibrate each body and hand separately. Preserve the same grip through every pose, crossfade and loop.

## Realistic articulated body

Start from the dressed skeleton's rest matrices and native units. Separate pelvis translation, spine twist, clavicle motion and head intent. Determine foot contacts and the facing direction before resolving the poles. Move the shoulder girdle with reach. Give the hands and the loose clothing their own small follow-through only when the source supports it. Inspect the cuff against the hand and inspect the jacket behind each arm. Check skin deformation and fast turns in profile. Twenty screen landmarks cannot determine every finger, twist bone or depth channel on a 65-bone rig. Record the reconstruction assumptions and review any hidden stretch for discontinuity.

## R15

Map root and upper and lower torso separately. Use the actual rest axes through upper arm, forearm, hand, thigh, shin and foot. Check elbows and knees against the source planes, keep poles continuous across a straight limb and use the shoes' actual heel, ball and toe. Match forward reach and hand height at both reversals. Preserve the contact order when changing the length of a stride. Verify the new speed against distance per repeated cycle. Confirm the first pose and velocity on both sides of the join.

## R6

A single rigid limb has two jobs. Aim its long axis like the filmed forearm or shin when visible. Use the upper segment and bend phase to translate its top throughout the swing and return. On a rigid reference use garment direction, hand and shoe outlines, contacts and adjacent frames as evidence. Label inferred elbows and knees. Never claim measured hinge angles from an unarticulated block.

1. Measure the true top center in the part's rest frame. Let M be its evaluated world matrix, T the torso world matrix and p the local top point. Compute the current top in torso space as `inverse(T) @ M @ p`. Subtract the top measured the same way at rest. Use homogeneous points. If the character faces local −Y and Z is up, forward is minus the Y difference and down is minus the Z difference. Check conventions on the neutral actor first.
2. To key a desired top in torso coordinates solve the part origin as `desired_top - relative_rotation_scale @ local_top`. Convert the resulting transform into the rig's pose basis with its parent and bone rest transforms. A key on an offset pivot can leave the rotated top stationary. Verify the result on reopened matrices.
3. Follow the active art direction. For example, a bent knee can bring its trouser top forward. A bent elbow can bring its sleeve top back and lower. Trace each path through the return, with no fixed offset during a large swing. Follow observed torso lean and shoulder turn. Seat the head on the torso. Keep the moving leg tops visually connected below the waist. Use the actual per-clip travel budget and record any approved change. Check displacement magnitudes and signed forward lead in both torso space and side view, especially under deep torso pitch.
4. Compare the sleeve and trouser outlines over the same video frame. Compare block angle, hand reach and height, passing knee lead, toe direction and which surface touches the ground. A stationary top, a persistent gap, a clipped torso, a sudden reversal or visible planted slide warrants another pass. Check several window lengths and fractional frames. A numerical stall threshold is a screening test. Small swings and off-axis motion can still look stiff.
