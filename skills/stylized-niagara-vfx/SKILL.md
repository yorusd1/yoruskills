---
name: stylized-niagara-vfx
description: Build or revise original stylized 3D game effects in Unreal Niagara from concept art, from one impact to a whole filmed attack. Use for animated powers, beams, energy balls, sword slashes, auras, trails, impacts, explosions, elemental effects, living flipbooks and registered motion comparisons. Skip for still illustration alone, generic engine setup or purely realistic simulations.
---

# Stylized Niagara VFX

Deliver one functioning effect at a time. Keep the original version, pilot, final and comparison easy to distinguish. Get the result on film before claiming it works.

## Establish the action

- Check provided files for a selected image, an approved style reference and a previous take. If art is missing, ask “Do you have concept art for this effect, or would you like to generate it with an image tool you have?” Offer the available options, such as GPT Image or the user's configured API. Accept a sketch. With neither art nor an image tool, draw three key moments yourself by script, showing camera, large shapes and tones, and use them as the target. Follow their choice, check the cost before paid work and get consent before private inputs leave the machine. Never request a key in chat.
- If generating, supply the approved style image as a reference when permitted. Describe an original effect, action phase, perspective, scale cue, light direction, horizon, materials, gaps and floor response. Keep logos, text, interface, blood, gore, skulls and bones out. Keep the chosen image and provider record. Request another angle or phase only where the first leaves a material ambiguity. Follow existing approval for a style series.
- Read the ability definition and current implementation. Identify origin, axis, attachment, trajectory, reach, duration, impact, recovery, point of view and what players must still see. If design and implementation conflict, say which the study follows. Inspect prior footage for motion, layer roles and mistakes. Keep other games' assets out of the project. An effect without a caster, such as a strike from the sky, starts from its target: what stands there, what the blow does to it and what stays.
- State a motion brief in plain words. “At [phase] the eye follows [path]. [Front mass] crosses [inner shape]. [Opening] stays visible. At [event] the form breaks into [response].” Note any inferred depth.
- For a filmed attack, list the beats and one camera for each before building. Look along the force, from behind one of the fighters or past the source, so that near things are large and far ones small. A view from steeply above turns a floor into a wall and a beam into a tube. For a blow from the sky stand low and keep the picture above the target free.
- Measure the art. Write down the camera, two landmarks, where each large shape sits and how big it is as a share of the picture, how many large pieces there are, the share of each tone and the empty space. These numbers are the target of the pilot.

## Draft outside the engine

A build can take many minutes, a draft takes one. Settle shape, tones and timing first.

1. Draw the effect with `scripts/draft.py`, from the registered camera. A small Python scene names the meshes, one shading rule for each layer, the lamps and the tone curve, and the script draws it on the processor in seconds, even while the engine is busy. Start from `scripts/draft_example.py`. Keep each rule short, so that it moves to HLSL line by line. With a C++ compiler on Windows, Direct3D's software device can run the material's own HLSL instead. Keep all shading in include files then, so that draft and engine read the same code. A draft shows place, silhouette, tones and timing. It can't show shadows, outlines or cost.

   ```sh
   python scripts/draft.py scripts/draft_example.py rows.jpg --times 0.05,0.2,0.25,0.3,0.35,0.4,0.5,0.62
   ```

2. Lay eight moments beside the art, enlarged. Fix the largest difference first: place and size, then silhouette, then tones, then detail.
3. Show the person a short moving draft early, say what it is made with, and ask one question. Build what they confirm.
4. Build when the draft holds. Lay the first engine still beside the draft. If it went flat or coarse there, look for the fault in material, sorting or exposure, not in the drawing. Mend the draft too: take over the tones of floor and bodies, the lamps and the post process from that still, or every later look at the draft misleads.

## Build in Niagara

Use the user's existing build and capture tooling where available. Work in a new version or isolated study. Retain reproducible seeds and timings. Read [Niagara construction](references/niagara.md) for renderer choices, texture sampling, tones and debugging, [Drawings that live](references/living-drawings.md) for flipbooks and burn-out fields, and [Anatomy of an attack](references/attack-anatomy.md) for beats, layers, air and dust with starting numbers.

1. Block real depth, motion and silhouette from the chosen camera. Project the anchors and compare the pilot to the art **before** adding detail. Orbit the camera and check the reverse, high angle, floor and caster view, and every view that will be delivered. Fix paper-thin sections in geometry. Cards that turn to the lens show their flat pages from above: find the angle up to which they hold, or lay some of them flat.
2. Start with a few large hero shapes. Add middle and small ones only where the large ones leave the eye nothing. Pieces of one size spread evenly read as confetti. Loose stones left to chance nearly always hang side by side or one before the other, so compute their ways in the picture and try seeds until none do.
3. Give one flame one field of heat, and take all its tones from it, so that white lies inside pale and pale inside colour. Soft inside, crisp only at the outer edge. Where that edge is torn, take the white from a calmer outline, or it gets the same teeth. Preserve strong value groups and a clear direction. Use hard graphic cuts for pigment, intentional transmission for water or glass and local emission for light. Avoid compulsory outlines and feathered rectangular edges.
4. Match owned texture packs to specific jobs. Lay the whole pack out on contact sheets and pick by outline. Burn the chosen sheet once from start to end before it goes in, because round lobes turn into fingers and small animals while they go out. Draw by code what has to start and end at given points, such as bolts and cracks. Inspect channels, rows, orientation, color space and padding. Add original drawings or changing 3D fields for missing motion. Keep the concept out of the runtime material. Record texture provenance privately and confirm real material bindings after compilation.
5. Animate shape and topology. Every rendered frame of a flame is a new silhouette. Let nothing ride along unchanged with a moving body: a ring, a stroke or a veil is born, opens, is torn and gone, and a new one follows. Stagger clocks for the mass, cuts, sparks and pressure. The power must move with a locked camera.
6. Let the power act on its place: colored light on floor, bodies and dust, stones lifted, air parted, hair and clothes moved a moment before it passes. Keep the floor stable. Decide where the lamp stands. Behind the hero it leaves a dark shape with one burning line and throws long shadows toward the camera. In front of the hero it turns everything pale, and the line drowns.
7. Give release its own non-looping sequence. Fire is eaten from its root and opens in the middle, smoke separates into wisps, stone and ice break. A bolt or a splinter of light first grows thin, then opens gaps, and each piece ends in long points. Broken while it is thick, its last bits are boots and horns. Nothing fades evenly. Track one puff to catch a solid contour rotating upward.
8. Rebuild after each correction and replay from the same camera. Preserve the earlier take. Check for clipping, repeated accents, missing frames, aliasing and hidden negative space. Profile the target engine on relevant devices before claiming runtime performance.

If you can hand work to helpers, give each one effect in its own project copy, the measured numbers and the accepted take. Renders still go one at a time.

## Judge the motion

Use [the overlay and capture guide](references/review.md) with `scripts/review.py`. Register the concept once per view using a translation and one scale. Compare the full silhouette and a detail region. Hold the reference fixed while playing, blending, wiping and stepping through the render. Keep an independent measurement free to disagree. Compare corresponding elapsed times at different frame rates. Use real-time playback for the main decision, slow playback for diagnosis.

Lay consecutive frames in rows with `scripts/frames.py`: a single good still hides a frozen or broken neighbour. Read each silhouette alone, without color (`scripts/draft.py --shape` draws it), and change it if it says something else than the effect. Do it again in the finished film with every part in it: two harmless stones in front of a harmless flame can make a face. Shapes that look like something else are the largest part of the work, new ones come with every build, and nobody sees them on the rows. So enlarge the middle of the effect and every place where it touches the set three to five times, frame by frame, in every delivered view and before any slow motion, whether something looks doubtful or not. The review guide lists the usual figures, their causes and their mends. When no build is left, a camera a few meters further to the side can still take two stones or sparks apart. Count the flashes with the same script and keep three or fewer in any second.

Check clean footage and effect-only footage where possible. Inspect every part of the tail, including the last visible frame. Verify the saved Niagara system, texture dependencies, compilation, real render size and actual decoded motion. Describe any missing checks. When a comparison exists, present matched shots with clear labels separately from the clean footage. Keep untouched native takes and note any lens finish, edit or retiming. Warn about quick flashes.

When a new version drops or adds a part of an accepted one, say so before showing it.

Hand off the system path, clean film, moving overlay, previous version, key timestamps, one concrete correction, outstanding decisions and a reproducible build record. Separate engine study, port, in-game playtest and release status. Keep licensed textures, raw takes and private inputs local unless specifically cleared for sharing.
