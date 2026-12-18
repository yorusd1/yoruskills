# From an actor to a selected video source

## Build the input on the intended rig

For an armed take, [fit the grip](weapons.md) on the dressed starting pose before making the plate. Keep the hand contact and working end legible. In the motion prompt specify which hand holds each weapon, its carry direction and any intentional release. Ask for the handle to stay fixed against the front of that hand as the arm moves. Treat generated grip drift as a reference error to correct during transfer.

1. Work on an isolated duplicate of the trusted original dressed rig. Keep units, root, rest axes, body scale, skin and wardrobe. Sample the evaluated armature after constraints. Use a relaxed balanced stance with elbows and hands visually separated from the waist, feet on the ground and the head seated. Keep the character's actual handedness. Omit targets and props for unarmed travel. For a loop request a clear passing or mid-stride phase as both image endpoints when appropriate. Save the neutral calibration separately.
2. Choose a locked full-body camera that separates the important limbs. For straight travel test a side or three-quarter angle. For gestures check overlap at maximum reach. Keep room above, below and along the complete path. Use even lighting, a neutral matte background, visible foot shadows and square pixels. Render the actual costume in Blender at the provider-supported aspect. Keep the clean image and the annotated input. Use untouched local art for the character.
3. Project bone heads and tails with the same evaluated camera. Use pearl for spine and central landmarks, aqua for the actor's left and amber for the actor's right, regardless of screen side. If present, use mint for accessory registration. Draw thin connecting strokes and small contrasting rings in an overlay pass after rendering, using the projected coordinates. Keep the face, hands, garment edges and feet legible. R6 uses its actual rigid pivots and endpoints. Never mark a fictional middle hinge as observed.
4. Write a matching JSON beside the PNG. Include the exact rig and source hash, fps, image pixel dimensions, camera world matrix, projection parameters, actor root, per-bone rest basis, bone head and tail world positions, depth and pixel coordinates, marker anchors and palette, and final PNG SHA-256. Use top-left pixel origin. For Blender's normalized view coordinates compute `u = x * width`, `v = (1 - y) * height`. Record the resize or crop into any analysis grid separately. Confirm the PNG and sidecar refer to the identical frame. Check overlapping markers, applied modifiers, shadows, floor contact, framing and unintended costume intersections. Re-render a new version on failure.
5. For the local orthographic format run `python scripts/check_plate.py <path-to-png>` from this skill directory. It checks the PNG digest, native dimensions, calibrated projection and any reported outfit conflicts. It cannot see the colored strokes, detect a poorly posed rig or verify a missing collision report. Inspect the actual rendered image as well. Use the calibrated projection for perspective cameras instead of this orthographic check.

### Orthographic sidecar

For `pose.png` write `pose.json` in the same folder. The checker takes `rig` (name), `png_sha256` (lowercase hex), `pixels` (width, height), `projection` (`ORTHO`), `camera` (the 4 by 4 camera world matrix in rows), `scale` (horizontal span in world units) and `bones` keyed by bone name. Use a centered, unshifted camera, unit axes and square pixels.

For example, with a 640 by 480 image, a camera at (0, 0, 5) facing down the negative Z axis with no rotation and a horizontal span of 4, this is one entry in `bones`.

```json
{
  "UpperArm": {
    "head": {"world":[0,0,0], "pixels":[320,240]},
    "tail": {"world":[0.5,0.5,0], "pixels":[400,160]}
  }
}
```

Use unrounded coordinates from the actual projection. Optional `markers` map a name to the same world and pixel fields. Only include `solve720` for the 720 by 540 comparison grid. Record `costume_intersections` as an empty list only after checking for collisions. Omit the field if unknown and report that gap. Keep the rest and timing data from step 4 alongside these fields for reconstruction.

## Request the performance

Read the selected provider's current connector instructions and available model/version, duration, resolution, aspect, endpoint and cost capabilities. Ask for a quote before charging. State the count, seconds, resolution, provider and total in that provider's credits. If a provider offers no live quote, label the estimate, cite its basis and get a bounded approval. Keep direct and third-party balances separate. A previous quote is historical evidence only. Respect the user's approval, retry cap and input-sharing scope. Check job history before resubmitting a delayed response. Never upload, spend or publish just because the skill was invoked.

Example for a transfer-friendly gesture

> One uninterrupted five-second game character performance. Begin in the supplied neutral pose. Ease into one friendly wave, change direction twice and settle. The other arm relaxes with a slight shoulder response. Keep both shoes planted, the body shape and costume consistent and the colored rings fixed to their corresponding joints. Static full-body camera, unchanged background and lighting. No cuts, added characters, text, blood, gore, skulls or bones.

Example for a repeatable run

> Match the supplied passing stride at both ends. Run in place at a steady tempo through several complete left-right cycles, with natural torso motion and alternating arm swing. Let each supporting shoe move back evenly before toe-off. Keep the same actor, markers and rigid part count. Locked three-quarter camera, visible feet, no startup or stop, no camera moves, props, text, blood, gore, skulls or bones.

## Close the source record

Keep a receipt for each attempt including input hashes, exact model, provider, prompt, settings, job ID, status, estimate or actual charge, source path and digest. Inspect the actual decoded dimensions, frame count, timebase and first and last images. Reject camera jumps, identity drift, extra limbs, vanished feet or a discontinuous stride. Label dropped or occluded landmarks. Retain originals and keep a decision per take. A discard skips translation. A selection starts the overlay workflow. Preserve later explicit source overrides, then return to shot registration and saved-file checks in SKILL.md.

Before fitting motion, compare the input hashes and the returned clip digest with the selected take. Check both endpoint images when the generation used a start and end frame.
