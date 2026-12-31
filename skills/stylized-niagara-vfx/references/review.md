# Review one take

## Choose the registration

Use a locked camera and a constant-frame-rate clip for the comparison. Keep a separate moving shot for parallax. Mark the same point and one corresponding length on the concept and the render. For a vortex use the foot and height, leaving lean and width free. For a contact use the point of impact and a known distance on the floor. For a held cast use the hand and a character dimension. Use the radius of a sphere only if testing its rim or interior rather than its size. Keep distinct phases separate when the art changes cameras.

Measure from the upper left in the original pixel grids. The script applies one uniform scale equal to film length divided by art length. Then it aligns the anchor and keeps that transform for the whole shot. No rotation, anisotropic stretching or tracking. If perspective disagrees, move the camera and render again.

## Run the portable viewer

Use Python 3 with NumPy and OpenCV including video decoding and WebP. Run from the skill folder. Supply flattened concept art and a local constant-rate clip. The command below is an example with a 2720 × 1530 drawing and a 1920 × 1080 movie. Replace all measurements.

```sh
python scripts/review.py concept.png study.mp4 review.html --art-anchor 1727 748 473 --film-anchor 1219 528 334.47 --start 0 --count 48 --key 24 --crop 728 48 960 960 --width 448
```

The first frame and key are zero based. The key is relative to the start. Crop coordinates and dimensions are in film pixels. Omit the crop for a full-frame review. Use a new filename to keep each take. The viewer embeds compressed previews for offline use. Treat it as private because it contains artwork and footage. The tool limits the estimated decoded WebP set to 192 MiB, reducing preview size as needed. Allow extra memory for the browser, canvas and encoded data. A shorter selection preserves more resolution. The viewer opens paused. Use the arrows to step, the slider to scrub, or the speed menu to review. Side-by-side, blend, wipe, motion and art views use identical registration. Use the native clip for final color and timing decisions. The preview cannot prove native render size or smooth realtime performance.

The adjacent JSON records both original anchor triplets, input file hashes, art size and estimated decoded preview bytes. It reports decoded size, frame rate, registration and overlap, per-frame brightness percentiles, vivid and bright coverage, exact repeats and percent of pixels changing by more than eight code values in any BGR channel. Color statistics use only the valid intersection. Motion compares the entire selected crop. These HSV thresholds describe a display image. They cannot measure physical opacity. Keep the same exposure and region and test against different ground values. Inspect the first and last frame and every low-change interval. Camera motion can hide a frozen effect and compression can hide a repeated frame. Verify uncompressed source frames and step through the release on a fixed camera.

## Rows and flashes

```sh
python scripts/frames.py study.mp4 rows.jpg --frames 120-143 --columns 6
python scripts/frames.py study.mp4 rows.jpg --frames 180-190 --crop 400 0 640 480
python scripts/frames.py study.mp4 --flashes
```

Read every frame around release, contact and burst one by one. Then look at the middle of the effect and at every contact three to five times enlarged, whether they look doubtful or not. The flash count finds the second in which a quarter of the picture or more goes bright and dark together most often. Keep it at three or less. It also names flicker that every spot makes on its own, as with streaks racing past the lens. The script is a working check and does not replace a certified test.

## Pasted pictures

An effect looks cheap the moment one shape reads as a flat picture laid over the scene. Search every take for these and mend the cause:

| What it looks like | Cause | Mend |
|---|---|---|
| Paper, a sticker | A closed outline around one flat tone, standing alone | Let it grow out of its body. Grade it from the root to a see-through tip |
| A cutout that slides along | One drawing kept while the shape travels | New drawing every frame, or let it burst where it stands and stay behind |
| A white diamond or blade | A ring that turns its edge to the lens | Thin it to a hair and fade it before the edge faces the camera |
| A block, a stub, a leaf | A stroke of wind pointing at the lens, or short and wide | Shrink the width with the angle to the lens and with the length |
| Strips of cloth, brush strokes | Broad strips of one tone, upright or on the floor | Lay them along the motion, halve the cover, tear the leading end |
| A colored wall of light | A glow that outlives its source | Tie the glow to the part of the source still visible |
| A small white block | The last bit of a fire, still white, cut straight by the ground | Take the white out before the fire is lower than a meter, sink its foot into haze |
| Petals or confetti | Embers that live on in daylight | Burn them out before the light comes back |
| A glow with a straight side | Its card or strip ends before the light does | Let it reach nothing inside the card, and at both ends of a strip |
| A chain of equal lumps | Rubble of one size in a row | Mix large with small, sink some halfway, leave gaps |

Let some of every wrapping layer pass behind the body so the body hides it. Add no shape that is neither in the approved art nor in the request. If the effect seems to need one, ask first.

## Chance figures

People see faces and animals first and the effect second. Read every shape alone, then the finished picture again, because three harmless layers can make one figure. For the shape alone, cut a glowing thing out by how light it looks. Cut at its halo, or by its brightest channel, everything is a sausage.

| It reads as | Cause | Mend |
|---|---|---|
| Wings, raised arms, a bow tie | Even steps to the left and right of something upright, arms at one height | Choose angles and lengths by hand, no two alike, and tilt the whole |
| A pair of eyes | Two like things side by side at one height: sparks, stones, holes, dark shapes before a light | Give one another place, size or time |
| One eye | A small dark thing before a pale round one, or white in a round hole | Another way for the small one, or fill the hole with torn white |
| A face, an animal's head | Dark spots under a notch, one dark spot in a bent flame | Leave a layer out there, the chips or their shadows |
| A paw, an insect | Short thick pieces from one root, a few bits round one point | Thin and long, starting a little off the point |
| A little figure | An ember on a round puff, a small puff standing alone | No embers in front of dust, no single puffs |
| Fingers | Round lobes in a sheet of dust or smoke while it goes out | Other cells, eaten from the top down |
| A worm, a centipede | The short rest of a thread, even side cracks | Thin into a point and gone before it is short, uneven side cracks |
| A cross, a star, a sign | Points at even angles that stay | One line instead, or an uneven flicker |

Numbers find the places where two things meet in the picture. Only the eye decides whether they make a figure.

## Review loop

1. Match the main trajectory, peak height, contact and foreground overlap. Check full scale and a close crop. Preserve the strongest empty spaces.
2. Compare the dark mass and highlight coverage at the key pose and adjacent frames. If detail disappears, reduce additive coverage before changing pigment. Check emission on both a bright and dark stage.
3. Fix one cause at a time. Retain the corrected and original cameras and compare equal elapsed time. If a small flash repeats in a grid, inspect the exact atlas region and sampler.
4. Confirm all expected frames are present, finite and correctly sized. Decode the delivery file all the way through and verify cut order. Record raw dimensions separately from encoded dimensions and texture resolution. Check for unintended still holds and deliberate slow motion.
5. Read each silhouette alone, small and without color, with the table above beside it. Watch as well for limbs, feathers, a row of equal strokes like a fishbone, bent bars instead of lightning, popcorn instead of dust, contour lines at a border. Change what says something else than the effect.
6. Watch a final normal-speed run. A beautiful key frame can hide a sluggish subeffect. Show the changed take and explain what remains uncertain.
