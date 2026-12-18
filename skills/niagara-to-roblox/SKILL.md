---
name: niagara-to-roblox
description: Bring a finished Unreal Engine Niagara effect into Roblox Studio so that it looks the same there, layer by layer, in real 3D, and prove it with a side-by-side film through the same cameras. Takes any Niagara system apart inside Unreal (every mesh layer's real shape and every particle's painted surface, frame by frame), rebuilds it in Studio as real meshes and cards that keep their own place, timing, transparency and glow, films both, measures how far apart they are, and makes a kit a Roblox game plays with one module. Use it whenever someone wants an Unreal or Niagara VFX in Roblox, asks to port, export, convert, bake or recreate an effect from Unreal to Roblox, wants a Roblox effect to look "exactly like" its Unreal original, asks why a ported effect looks flat, washed out, too dark or like a sticker, or wants Niagara and Roblox compared side by side, even if they only say "get this effect into my Roblox game".
---

# Niagara to Roblox

A Niagara effect is a stack of layers: meshes whose materials move and paint them, and sprites. Roblox has neither Niagara's materials nor its particles, so nothing can be converted. What can be done is to **record what every layer really looked like and where it really was, and play that back**. This skill does it with one command line, `scripts/n2r.py`, and one small Unreal plugin it builds for itself.

`S` below is this skill's `scripts` folder.

## Why it is built this way

Three things make a ported effect look wrong, and each has its answer here. `references/how-it-works.md` has all of it; read it before changing any script.

- **Flattening.** Filming the whole effect into one flipbook gives a sticker: it has no depth, it can't be walked around, and the floor cuts it. Here every Niagara layer stays a layer. A mesh layer becomes real meshes, one set for each frame, standing where the material put each point. A sprite layer becomes cards that face the camera, turn round their own direction or keep their own, as the sprites did.
- **Light that doesn't add up.** Unreal adds light in linear light and shows it through a film curve. Studio blends in the square root of light and has a curve of its own. So each painted surface is turned into the texel that Studio will show as the same brightness Unreal showed, and it is drawn with light of its own that no lamp, sun or sky changes.
- **Guessing.** "Looks close" is not a test. The same plugin films Niagara through a camera, Studio is filmed through the same camera in a black room, and the two are measured picture by picture, for a still camera and for a full turn round the effect. A fault shows up as a number and as a picture of where it is.

## What it needs

- Windows, Unreal Engine 5 (made and tried on 5.8) with the project that holds the effect, and Visual Studio's C++ tools (the plugin is built once for each engine version).
- Python 3.9 or later: `pip install numpy scipy pillow opencv-python windows-capture`. With `ffmpeg` on the path the comparison videos are smaller and sharper; without, they are still made.
- Roblox Studio, with any place open in Edit. A way to run a line there: the Studio MCP server's `execute_luau`, or the command bar (View, Command Bar).

Nothing in the Unreal project is changed: the plugin works on a copy of the system in memory, in an editor nobody sees. Nothing is uploaded to Roblox until the last step, and only when the account's owner says so.

## The loop

Every effect gets a folder of its own, `~/.n2r/work/<short name>/` (set `N2R_HOME` to keep it elsewhere), and is called by its short name after `look`. Each step prints the next one. An Unreal step takes from twenty seconds to a few minutes.

### 0. Once

```
python S/n2r.py setup --project "D:/Projects/MyGame/MyGame.uproject"
```

Finds the engine the project asks for and builds the plugin (some minutes, once). If it fails, the last lines say why; `references/fixes.md` has the usual causes.

### 1. Look at what it is

```
python S/n2r.py systems
python S/n2r.py look /Game/VFX/NS_Blast
```

`look` runs the system unseen for five seconds (`--seconds` for more) and prints every layer: what it is, how many particles, when it is alive, how large, and every note about something that can't be taken over as it is (the list in `references/limits.md`). Then it finds where the effect really stands and how large it is, by filming it from three sides and from above (a mesh's own box says little once its material has moved its points), films a contact sheet, `look.png`, and says from which tick to which the effect shows, or, if it doesn't end, the loop that closes best.

**Read the contact sheet before going on**, and read the notes. This is where to decide, with the person:

- Does the take begin and end where it should? `bake --first N --frames N` chooses otherwise.
- Is something on the sheet not part of the effect? A showroom's floor, a backdrop, a card hundreds of metres wide that tints the screen: `look --without Floor,Backdrop` leaves layers out (they still run, so whatever reads their particles goes on working). Very large sprites are left out by themselves and marked LEFT OUT.
- Does the effect depend on its seed? `--seed` picks the take; the same seed gives the same take every time.
- Is it whole in the picture, with a little room round it? The review cameras come from this sheet. If it is cut or tiny, set `aim`, `eye` and `radius` in the effect's `effect.json` (centimetres, Unreal's axes) before filming.

### 2. Take it apart, build it, film the original

```
python S/n2r.py bake blast
python S/n2r.py build blast
python S/n2r.py film blast
```

`bake` records every layer for every frame. It first measures how large each mesh layer really gets once its material has shaped it, and gives each a picture with about one texel for every pixel the review camera sees of it, so a huge ring gets a large picture and a tiny chip a small one. `build` turns that into the kit: meshes, pictures in pages of 1024 x 1024, and a play list. It prints each layer's cost; the last line is the whole effect's (meshes, pages, triangles in the busiest frame). `film` makes Niagara's own pictures through the two review cameras: `cast` (still) and `circle` (a full turn round it while it plays slowly).

What to change when something is off:

| Seen | Do |
|---|---|
| Soft or streaky from close by (players will stand nearer than the review camera) | `bake blast --detail 2`: every picture twice as fine, four times the pages |
| One layer is soft or blocky | `bake blast --tile Layer=512x2048` (its picture, wide x high; `bake` prints the sizes it chose and what a texel covers) |
| Too many meshes, pages or triangles | `bake blast --detail 0.5`; `build blast --every 2` keeps every second frame; `--skip Layer` leaves one out; a shorter take |
| The project shows no film curve (tone mapper off) | `build blast --curve plain`, and `film` again |
| The effect is meant brighter or darker than Unreal shows it | `build blast --exposure 0.5` (stops) |
| It should be larger or smaller in Roblox | `build blast --scale 3.5714` (studs for a metre; the default makes a metre 3.57 studs, a stud being 28 cm) |

### 3. See it in Studio

```
python S/n2r.py push blast
```

copies the kit into Studio's own content folder (no upload) and prints one line of Luau. Run that line in Studio in Edit. It builds the preview and leaves `shared.N2R`:

```lua
shared.N2R.Run:play({ Loop = true })   -- watch it at the place's zero point
shared.N2R.Close()                     -- take the preview away again
```

Look at it from every side before measuring anything: a thing that floats, lies under the floor or faces the wrong way is seen at once.

### 4. Film Studio and compare

Start the grabber, then tell Studio to film, once for each move:

```
python S/n2r.py grab blast cast          (waits: "ready")
```
```lua
shared.N2R.Film("cast")                  -- in Studio, while the grabber waits
```
```
python S/n2r.py grab blast circle        and shared.N2R.Film("circle")
python S/n2r.py compare blast
```

While filming, Studio's lighting is set to a black room and put back afterwards. Both films are made without bloom: Unreal's bloom belongs to the project's post-processing, not to the effect, and Roblox adds a glow of its own to every light over 2 in any place that has no enabled `BloomEffect`, so the stage switches it off for the film. In the game, the glow is the game's to set (`references/in-a-game.md`). Studio's window may lie behind other windows, but it must not be minimised and the screen must be awake: Studio draws nothing while the screen sleeps (the grabber keeps it awake while it runs, and says so when Studio isn't drawing). With several Studio windows open, `--window "part of the title"`.

`compare` prints, for each move, how far apart the two films are where either shows something, and writes `compare_<move>.mp4` (Niagara left, Roblox Studio right) and `compare_<move>.png` (five moments, then the worst one).

**Open the picture. Numbers alone are not a verdict.** As a guide, from the effects this was tried on: 3 to 7 of 255 apart on average and a likeness of 0.88 to 0.95 is a match whose leftovers are edge smoothing and one-pixel sparks. Through the full turn, an effect whose materials read the camera measures worse in the moments those layers carry (one such effect: 10 apart over the whole turn, 4 to 6 in the moments without them). `look` and `build` name those layers, and `references/limits.md` says why. Over 15 apart, or one layer plainly brighter, darker, missing or elsewhere, is a fault: `references/fixes.md` lists what each kind of difference has meant so far and how to find which layer it is. Fix, build, push, film again. Say plainly to the person what still differs; never call it identical because the numbers are small.

### 5. Show the person

Send both videos and the worst moments, with the numbers and what is known to differ (the notes from `look`, and anything from `references/limits.md` that applies). The side-by-side is the proof; let them judge it.

### 6. Into a game

A preview lives in Studio's content folder and can't be saved with a place. A game needs the kit's pictures and meshes as Roblox assets:

```lua
shared.N2R.Publish({ Yes = true })   -- again until it says DONE (Roblox takes only so many uploads a minute)
```

**This uploads to the Roblox account that is signed in, so ask its owner first, every time**, and look at the kit's pages before sending them (`<work>/<name>/kit/*.png`): they are what Roblox's moderation sees. When it is done, `ReplicatedStorage.NiagaraKits` holds the kit and the module that plays it, and `shared.N2R.Use()` plays the uploaded kit in the preview so it can be filmed and compared once more. Then, in the game, on the client:

```lua
local Player = require(ReplicatedStorage.NiagaraKits.Player)
local run = Player.new(Player.kit(ReplicatedStorage.NiagaraKits.Blast))
run:warm()                             -- while the map loads: a first showing costs a moment
run:place(CFrame.new(position))        -- the system's own zero point
run:play()
```

`references/in-a-game.md` has the rest: looping a held effect, following a moving thing, tint, what a kit costs and how to make a lighter one for phones, and why the server only says when and where.

## Honest limits

It records one take: the effect plays back exactly as it was, every time. What reacts to the game while it runs (a beam that ends where it hits, particles that collide with the map) is recorded as it was in Unreal. Ribbons, light renderers, distortion and anything that reads the screen behind it are not taken over, and `look` says so for each layer it finds. Nor is the project's post-processing (bloom, exposure, colour grading): the take is the effect alone. The whole list, with what to do instead, is `references/limits.md`. Tell the person which of them their effect touches before they count on the result.

A material that reads where the camera is (camera vector, camera position, fresnel) is recorded as the review camera saw it. Shapes it turns to the camera stay turned to that one camera, so from other sides they thin out. The tool names every such layer.

## Files

- `scripts/n2r.py`: every step (`python S/n2r.py -h`). `engine.py` finds Unreal and runs jobs, `build.py` makes the kit, `look.py` holds the light, `studio.py` talks to Studio, `compare.py` measures.
- `engine/NiagaraToRoblox`: the plugin's source. `studio/`: the Luau that runs in Studio (`Player.luau` is the module a game uses).
- `references/how-it-works.md` (the method and its numbers), `references/limits.md`, `references/fixes.md`, `references/in-a-game.md`, `references/formats.md` (the files between the steps, for anyone extending it).
