# Three motions, independent of the skin

Choose the behavior the user likes. An ivory fantasy menu can use Burst. A paper bag can open with Orbit. Keep the chosen colors, icons and lettering. Motion controls position, visibility and timing.

## Key the change

Draw the settled state first. Mark where attention should go, what starts the move, what lands next and what confirms success. Make a layer list and sketch three poses. Set a pivot per part. For each group, author position, scale, angle, mask progress and opacity. Interpolate by elapsed time, never by adding a fixed amount per frame. Start with the examples below and shorten repeated navigation.

- A quick entrance can move most of the distance early and slow into focus. For normalized time t, try 1 − (1 − t)³. A crest may scale 0.88 → 1.03 → 1.00. Keep text stable at reading time.
- Give related items small offsets. Cap the last delay so a long list still feels responsive. Animate only visible rows. Use a stable random seed if the burst must replay identically.
- At a new request cancel old animations and invalidate callbacks with a transition ID. Start from the current visible pose. Keep the winning state, game data and current selection separate from the clock. On skip, render the final pose once. On reduced motion show the same information with minimal displacement and no flash.
- Distinguish status from spectacle. Only meaningful events deserve a long reveal. Play sounds at the matching visual contact when provided. Never let an idle glint cover a name or price.

## Burst

| From opening | What moves |
|---|---|
| 0–145 ms | A diagonal rim draws across the header. The background tint eases down. |
| 70–325 ms | The clipped body expands from the trigger. Tighten the diamond pattern inside its own mask. |
| 175–475 ms | Bring in cards in selection order. Stagger by about 40 ms and cap the delay at 150 ms. Let the icon crest the rim. |
| 258–510 ms | Ink, cost, progress and badges become readable. Settle the selected card once. |
| 490–680 ms | A short glint follows the selected edge. Its overlay never receives input. |

For a rare reward, separate the card face, crack, departing shards, dark figure, held prop, underlight, pedestal, lightning behind the body, front rim, drifting gold pieces, name and confirmation. An example 24 fps beat sheet uses frame 0 for the breaking card, 1–5 for the silhouette, 6–8 for the prop drop, 12 for the crown and forks, 17 for the name slide, 22 for traits and 24 onward for sequential stars. Keep the outline clear. Never flicker the entire screen. Continue a restrained particle drift while the player reads.

> Animate the window assembly with Burst. Use the empty panel, diamond material, rim and controls as separate parts. Let the selected unit cross the frame. Put lightning behind the hero, the pedestal rim in front of its feet, and a quiet field behind the name. Replay the same reward with no state change.

## Unroll

| From opening | What moves |
|---|---|
| 0–130 ms | Set the first folded edge at the anchor. Let a narrow contact shadow follow it. |
| 105–430 ms | Move a clipping boundary across a full-size paper surface. Follow it with a curved rolled edge and a small inside highlight. |
| 430–503 ms | Show the fully open blank paper. A brief hold lets the player see what changed. |
| 503–715 ms | Reveal ink, icons, labels and values **on the existing paper** with short uneven masks. |
| 710–838 ms | The selected tab settles and the bars fill into their end caps. |

On exit remove the ink first, then roll or fold the sheet away. During a swap keep outgoing and incoming panels distinct. Fold the outgoing sheet toward its hinge. Unroll the arriving sheet, hold it blank, then paint. No visible paintbrush or traveling ink that turns into a panel. Keep hard text at full scale inside a changing clip.

> Change inventory to settings. The old writing fades, the old sheet folds left, a fresh sheet opens from the right and stays empty for 70 ms. The writing lands in three quick groups. Freeze on the empty sheet, then let me replay at normal speed.

## Orbit

| From opening | What moves |
|---|---|
| 0–250 ms | Sweep a slim arc toward the chosen seal. Keep the center of rotation tied to the selected item. |
| 90–350 ms | Lift the empty panel a short distance with a slight depth change. |
| 165–460 ms | Place each icon on a short curved path. Keep its inner picture upright. |
| 255–495 ms | Fade in the title, values and description in reading order. |
| 450–720 ms | A tiny glint lands at the focus mark, slows and fades. |

Use x = cx + rx × cos(angle) and y = cy + ry × sin(angle) for placement along a tilted-looking ellipse. Let the orbit pass behind the hero on one side and in front on the other using separate arcs. Avoid rotating a page of text. Reverse the short path to close.

> Orbit the selected spell into the brass notch on the left. Keep its glyph upright, preserve my selected spell and let the description follow the seal by one beat. Cancel midway and reopen smoothly at the last selection.

## Title exercise

Use the approved illustration or redraw it in [YorusPhoto](yorusphoto.md). Show a separate draft and a final pose. For an energetic four-second title try twelve little crystals converging, a tapered ribbon, a rising emblem, two lettering groups on different beats, a ring behind the lettering, then a late glint. Keep the letters readable for the last second. For paper use unfolding ribbons and masks. For fantasy use a fine hand-drawn flourish, restrained parallax and a glint. A useful handoff includes the artwork master, individual transparent layers, timing keys and a playable preview.

Compare the authored poses with the actual result side by side at start, midpoint, impact, overshoot and settle. Match timing to the event that causes it. Confirm the final resting image equals the approved pose, including after replay and reduced motion.
