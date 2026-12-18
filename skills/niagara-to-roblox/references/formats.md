# The files between the steps

For anyone changing a script or reading a result by hand. Everything of one effect is in `<home>/work/<short name>/` (`<home>` is `~/.n2r`, or `N2R_HOME`).

| File | Written by | Holds |
|---|---|---|
| `effect.json` | every step | what is known: `system`, `name`, `first`, `frames`, `fps`, `sub`, `seed`, `eye`, `aim`, `radius` (centimetres, Unreal's axes), `loop`, `without`, `tiles`, `detail`, and the build's choices. Edit it by hand to move the review camera |
| `trace/trace.json`, `particles.bin` | `look` | every emitter's particle attributes for every tick, and every renderer with its settings, materials and notes |
| `look.png` | `look` | the contact sheet |
| `bake/take.json`, `<layer>.bin`, `particles.bin`, `shapes.bin` | `bake` | the take, below |
| `kit/play.json`, `*.png`, `*.mesh` | `build` | the kit, below |
| `film/<move>/f00000.png` | `film` | Niagara's pictures |
| `studio/<move>/f00000.png` | `grab` | Studio's pictures |
| `compare_<move>.mp4`, `.png`, `compare.json` | `compare` | both beside each other; for each moment: number, mean difference, share over 24 apart, likeness, lit pixels in each |
| `load.luau` | `push` | the line to run in Studio |

## The plugin, called by hand

In the editor's Python: `unreal.N2RLibrary.describe(system)`, `.trace(system, settings_path)`, `.film(...)`, `.bake(...)`. Each returns a JSON string and works on a copy of the system in memory. Settings are a JSON file.

Common: `out` (folder), `fps` (60), `sub` (sub-steps a frame, 1), `skip` (ticks before the first picture), `seed`, `offset` [x, y, z], `sun` and `sky` (the plain light for lit materials), `without` (emitters or layers that are not drawn).

- **trace**: `frames`.
- **film**: `width`, `height`, `shots` (each `[tick, eye x, y, z, target x, y, z, field of view across]`, ticks never going back), `smooth` (1 to 4: drawn that many times larger and brought down), `as_is` (don't make it repeatable). Writes `film.f16`: raw linear RGBA half floats, picture after picture.
- **bake**: `frames`, `eye`, `aim` (the review camera, for anything that asks for a view direction), `sheet` (2048), `tiles` (`{layer or kind: side in pixels, or [wide, high]}`; a side is shaped by the mesh's own stretch, two numbers are taken as they are, up to 4096), `only` (layer names), `watch` (a tick: also writes the stand-ins as the review camera sees them, to find a fault).

## take.json

`system, frames, kept, fps, offset, eye, aim`, then:

- `emitters`: for each, `alive` (particles in each frame) and `attributes` (`name: {type, width, data}`, pointing into `particles.bin`).
- `layers`: for each, `name`, `kind` (`mesh` or `sprite`), `emitter`, `entry`, `most` (particles at most), `about` (the renderer: `facing`, `alignment`, `pivot`, `cells`, `binds`, `sortHint`, `wears` with each material's `blend`, `twoSided`, `unlit`, and `notes`), `tile` [w, h], and `frames` (for each: `alive`, and where its paint and place sheets lie in `<layer>.bin`).

A paint sheet is half-float RGBA: the surface's light over black, and how much it hides. A place sheet codes each point's position: centimetres = (value - 1024) x 6.25 + the point's rest position; 0 means nothing there. `scripts/take.py` reads all of it (`Take(folder).layers[n].paint(f)`, `.places(f)`, `.particles(f, "position")`).

## play.json

`made, name, short, fps, frames, every, most` (the light white stands for, 2.56), `scale` (studs for a centimetre), `box`, and `layers`:

- a mesh layer: `kind: "mesh"`, `stem`, `pages`, and `frames`: `[{f, parts: [{mesh, page, kind, at, tris}]}]`. `kind` 1 is solid, 2 is seen from both sides, 3 both. `at` is the mesh's middle in studs.
- a card layer: `kind: "face"` or `"axis"`, `stem`, `pages`, `tile`, and `frames`: `[{f, rows}]`. A row is `page, x, y` (its picture's corner on the page), `position x, y, z`, `width, height` (studs), `rotation` (degrees), `red, green, blue, cover`, `toward the eye` (studs), `offset right, up`, and for `axis` its direction `x, y, z`.

Pages are named `<stem><two digits>.png`; a mesh's file is the name the play list gives it, with `.mesh` (Roblox's own mesh format, version 2.00, written by `scripts/rbxmesh.py`).
