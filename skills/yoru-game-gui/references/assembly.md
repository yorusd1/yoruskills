# Convert the chosen still into controls

## Work backwards from a click

Take a screenshot of the settled concept. Write down what must happen if the player presses the primary action, changes selection during entrance, cancels it, comes back, or holds the controller stick. Mark the safe center, the label users read first and any content that moves behind a border. This identifies which parts cannot share an image.

Example of a reusable inventory slot:

| Part | What to keep | What to change at runtime |
|---|---|---|
| Slot hit area | Shape and safe minimum size | Focus, navigation and action |
| Surface | Empty center and replaceable edge | Theme, hover and disabled tint |
| Pattern | A small seamless tile behind the icon | Crop, repeat period and phase |
| Picture | RGBA cutout or a live viewport | Item, scale, pose and overlap |
| Information | Text region and alignment guides | Name, count, cost and shortcut |
| Selected state | Check mark and outline | Visibility, focus and rarity label |
| Feedback | Highlight and small ink or light marks | Position, timing and intensity |

Keep one source of truth for each value. A disable state needs a reason. Change focus with a distinct edge or symbol as well as color. Never make the icon, label and invisible hit target all trigger the same action.

## Recover the assets

1. **Map the design.** Save the concept width and height. Record every part’s ID, parent, source rectangle, pivot, clipping parent, destination anchor and draw order. For an atlas, record the slot and the visible silhouette separately. For a native layout use the engine’s logical units.
2. **Clean the background.** Ask for an empty world at the exact same lens, horizon, perspective and light. Fill any hidden shapes. Leave the center open for the live actor. For a native game, the actual camera can supply the background. A depth-projected still supports small shifts. It cannot reveal the other side of a ship.
3. **Separate big groups.** With a capable provider, request aligned, full-canvas layers using the supplied reference. Use the original ratio. Specify each surface and explicitly remove live labels. For the Google helper use one line per layer, back to front. For providers that return a single image, make one request per required asset or cut it out with paths and masks. Keep an untouched source.
4. **Process one component at a time.** Make a blank card, rebuild the hidden rim and recover the icon independently. Cut two copies of a decorative orbit, a rear arc and a front crossing. Assign glow and contact shadow to their own layers. Remove any outline or shadow that came from the old background. Use real alpha. A checkerboard painted into RGB remains visible in the game.
5. **Preserve alignment.** If trimming transparent pixels, store the original canvas coordinates. For a trimmed rectangle at (x, y) of size (w, h) and normalized pivot (u, v), place its anchor at (x + u × w, y + v × h). On a scaled artboard multiply by the same scale and add the artboard offset. Preserve aspect ratio. Bleed the edge color into transparent atlas padding to prevent dark fringes. Check neighboring cells and avoid reducing a one-pixel detail to a fraction of a screen pixel.
6. **Overlay and inspect.** Stack the results at their original coordinates. Blink the source at 50% opacity, then inspect every edge on black, white and the game world. Move the subject aside and look for painted ghosts, words, duplicate characters and holes. Replace damaged details locally. Keep both a master and optimized game files.

### Prompt for a clean world

> Rebuild only the scene behind this interface. Keep the same view, horizon, lens and shadows. Reconstruct the missing rail behind the character and the floor behind the inventory. Clear all people, lettering, HUD, frame, labels, currency and control shadows. Fill the entire canvas. No blood, gore, skulls or bones.

### Prompt for an illustrated item

> Isolate the compass in its original pose with space around its delicate points. Complete the brass edge behind the badge. Remove the badge, square plate, lettering and cast shadow. Return transparent pixels outside the compass. Keep the interior glass and pointer opaque. No blood, gore, skulls or bones.

When a provider has no transparency, ask for a contrasting solid field absent from the asset, draw a mask, inspect fine edges and restore semitransparent glows separately. With several icons use an equal-cell sheet, consistent camera and generous gaps, then check for omitted or overlapping items before cutting.

## Assemble

- Keep background, actor, main composition, effects and diagnostics in distinct groups. Provide separate visibility toggles. Hide the scenery with one flag independent of the screen route and time. The overlay must stay interactive. Avoid baked transitions in this proof.
- Keep artwork proportional. Use a nine-slice only for the flexible center of a panel. End caps, chips, corners, crests and text retain their original proportions. Clip repeating glass or paper inside the border. An icon that projects past the top belongs beside the clipped body in an unclipped wrapper.
- Keep the busy pattern away from small text. Sample colors in a settled frame and during a flash. Put a dark wash behind white labels or use dark ink on a light surface. When meaning depends on rarity, include a name or symbol. Check common, rare, super rare and legendary if relevant.
- Keep headlines, labels, counters and button hints editable. Reserve space for two times the sample label, thousands separators, empty totals and a localized currency. Use aligned tabular figures. Wrap descriptions, measure and shorten one-line buttons, and test fallback fonts before shrinking text. Never crop item names silently.
- Draw the meter track, fill, emblem and value separately. Clamp the fraction to 0–1 and handle a zero maximum. Anchor fill at the starting edge. Keep its brush tip or rounded cap unscaled. Move a clipping mask over a fixed texture to vary the length. If two bars meet a crest, place their inner ends just under it.
- Layout the HUD around viewing and movement space. Use native safe insets. Reserve the lower corners for thumbstick and jump on phones. When a desktop list gets too dense, reflow or paginate categories, keep the selected detail and primary action visible, and offer back on every device.

### Roblox path

Use an isolated test place for experiments. A ScreenGui that survives respawns needs ResetOnSpawn false. Use a scalable safe-area root, meaningful ZIndex bands and GuiButtons with Activated, Selectable and a predictable focus order. Pair cancel and back with touch controls. Limit device hints to the current input mode. Keep images in separate ImageLabels. Use Fit for icons, Slice for resizable empty panels and a clipped child for fills. A WorldModel and an independent Camera inside a ViewportFrame can show an actual model. A 2D cutout is also useful when labeled honestly. For a simple empty-baseplate demonstration, show the same ScreenGui against an empty camera view with no decorative art. Capture an input changing the UI there.

In a connected game, the server decides purchases, drops, experience and upgrades. Send one intent, disable repeat submissions while pending and present only the confirmed result. A local prototype can simulate those rules if it is clearly labeled. Never charge or draw from a replay callback.

## Completion test

Record a short uninterrupted pass. Open the panel, change an item, flip the world off mid-transition, press a second control, display focus, close, restore the world and reopen. Test a quick double press, an interrupted exit and a reduced-motion run. Compare one control at desktop, smallest landscape and any supported portrait sizes. Use a real device when available. List what was measured and what remains unverified.
