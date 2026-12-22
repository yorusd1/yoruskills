# YorusPhoto · draw and animate a game interface

Use this workflow for an original title, button, frame, icon or effect. Treat the concept as a guide to shape, color and spacing. Draw on fresh layers. Hide the guide before export.

## Draw the resting pose first

1. Match the game canvas and safe area. At the target size, mark the outer bounds, baseline, optical center and pivot. Keep every moving part aligned on that canvas. For cropped exports, record each part’s original bounds and pivot.
2. Draw the silhouette with a closed pen path. Start with corner anchors, then add handles where the curve changes direction. Cut holes in letters and icons with subtracting subpaths. Keep the path definitions so you can revise a filled edge.
3. Split parts by what needs to move or change color. For a button, separate the backplate, border, icon, label and selection light. Keep live text and changing values in the game. For a logo, separate the emblem, each line of lettering, front and rear strokes of an orbit, glints and impact marks. Finish any edges that moving parts will uncover.
4. Paint shadows and highlights on their own layers. A hard pressure brush gives a tapered rim. A soft brush gives a local glow. Place the strongest highlight where the light hits one corner. Inspect on a dark surface, a pale surface and the actual scene. Check the smallest intended size for closed letter openings and unreadable labels.

## Make the motion editable

Save the layered still as `art.pcraft`. Keep an optional backdrop hidden. Work on a copy called `motion.pcraft`. Create a video timeline, then add transparent video layers for independent motions. Draw each pose on its intended frame. A static paint layer stays visible across the timeline. Preserve the source artwork and timing table separately so a change can be rendered again.

For a two-second logo entrance at 24 fps, try these hand keys. The frame numbers start at zero.

| Frames | What to draw |
| --- | --- |
| 0–5 | A small glint contracts toward the pivot. Leave the title area clear. |
| 6–15 | Trace the rear arc and reveal the emblem from the center outward. |
| 16–23 | Bring in the title. Let the lower line follow three frames later. |
| 24–29 | Push the title to 105% on contact, then settle at 100%. Break the impact ring into fading fragments behind it. |
| 30–47 | Send a short highlight across one edge and hold the final pose long enough to read. |

Scrub in both directions. Check the frame before contact, the peak and the first settled frame. Export an RGBA PNG for the resting pose. For an animated overlay, export a numbered sequence of full-canvas transparent PNGs at the timeline frame rate. Keep the backdrop off and inspect the alpha at the outer glow. Reopen the native files, solo each track and compare the composite with the menu at display size. Give reduced-motion users the resting pose.

## Tested CLI example

With Node.js and `yorusphoto-cli` on PATH, save this as `gem.cjs` in a new empty folder and run `node gem.cjs`. It draws a three-layer gem, exports a transparent PNG, then adds a six-frame brush pulse to a separate twelve-frame project. PNG export flattens the visible layers in that PNG. The two native documents retain their layers.

```js
const {execFileSync} = require("node:child_process");
const run = (...args) => execFileSync("yorusphoto-cli", args, {stdio:"inherit"});
const json = JSON.stringify;
const cmd = (id, p = {}) => ["--cmd", id, "--params", json(p)];
const fill = (color, points) => [
  ...cmd("path.set", {path:{subpaths:[{closed:true, op:"combine",
    knots:points.map(anchor => ({anchor}))}]}}),
  ...cmd("path.fill", {color, opacity:100, feather:0, antiAlias:true})
];
run("run", "--new", json({width:256, height:256, background:"transparent"}),
  ...cmd("layer.setProps", {name:"Silhouette"}),
  ...fill("#211644", [[128,12],[225,86],[170,196],[128,244],[86,196],[31,86]]),
  ...cmd("layer.new.layer", {name:"Facet"}),
  ...fill("#5ce0d7", [[128,33],[204,91],[128,218],[52,91]]),
  ...fill("#5566df", [[204,91],[128,218],[128,103]]),
  ...cmd("layer.new.layer", {name:"Glint"}),
  ...cmd("paint.stroke", {preset:"Hard Round Pressure Size", size:12,
    opacity:0.95, color:"#fffcef", points:[[68,90,0.2],[91,72,1],[125,47,0.1]]}),
  "--out", "gem.pcraft");
run("convert", "gem.pcraft", "gem.png");
run("info", "gem.pcraft");

const flash = [2, 5, 10, 15, 8, 3].flatMap((size, i) => [
  ...cmd("timeline.setFrame", {frame:i+2}),
  ...cmd("paint.stroke", {preset:"Soft Round", size:size*2,
    opacity:0.9, color:"#fffbe1", points:[[124,46,1],[126,48,1]]})
]);
run("run", "gem.pcraft",
  ...cmd("timeline.create", {fps:24, duration:12}),
  ...cmd("layer.videoLayers.newBlankVideoLayer"),
  ...cmd("layer.setProps", {name:"Pulse"}),
  ...flash, ...cmd("timeline.setFrame", {frame:5}),
  "--out", "motion.pcraft");
run("run", "motion.pcraft", ...cmd("timeline.info"),
  ...cmd("timeline.setFrame", {frame:5}), "--out", "peak.png");
```

Open `motion.pcraft` at frame 5 to see the pulse. Frames 0 and 11 should match `gem.png`. The pressure triples are horizontal position, vertical position and pressure. In this example path opacity runs from 0 to 100 and brush opacity from 0 to 1.

## Example requests

- “Draw the selected inventory tab at its in-game size. Separate the rim, icon and hover light, and leave space for the live item count. Show the result on both bright and dark scenes.”
- “Design an original two-line title around a split star. Hand-key the star, lettering and glint separately. Deliver the layered still, editable timeline, transparent frames and a reduced-motion pose.”
