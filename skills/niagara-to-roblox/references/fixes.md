# When something is off

## Finding which layer it is

The comparison shows where the two films differ; these find out why.

- **Leave layers out.** `build <name> --skip A,B` and film Studio again: when the difference goes, it was one of them. `bake <name> --only Layer` bakes one alone.
- **Look at the kit's pages**, `<work>/<name>/kit/*.png`. A layer that is black, empty or a flat colour there was painted wrong in Unreal, not shown wrong in Roblox.
- **Look at one frame from every side** in Studio: `shared.N2R.Run:show(20)` holds frame 20. `shared.N2R.Run.Meshes[20]` lists what stands in it.
- **Ask the plugin what a layer is made of**: `python S/n2r.py watch <name>` prints what is known, and `<work>/<name>/trace/trace.json` has every renderer's settings, materials and notes.

## What each kind of difference has meant so far

| Seen in the comparison | Cause | Do |
|---|---|---|
| Every sprite four to six times too dark | (fixed in the plugin) flat sheets seen from behind, with a material that paints its back at 15 % | if it shows again on some material: that material reads `TwoSidedSign`; report it |
| A soft glow round the bright parts in Studio that Niagara's film doesn't have | Roblox adds a bloom of its own on every light over 2 when a place has no enabled `BloomEffect`. The stage switches it off while filming | in a game this glow is wanted or not: see `in-a-game.md` |
| The full turn shows the effect swinging out of the picture | the review camera circles the wrong point | `look` again; or set `aim`, `eye` and `radius` in `<work>/<name>/effect.json` by hand (centimetres, Unreal's axes) and `film` again |
| Edges differ, the insides match | Niagara's film not smoothed | `film --smooth 2` (the default) or 3 |
| A layer is soft or streaky, a thin spike or line is shorter or dimmer | its picture is too coarse for how near the camera is. `bake` prints each layer's picture and what a texel covers | `bake --detail 2`, or `--tile Layer=WxH` for that layer alone. A surface whose picture is very long one way (a ring made of one strip) stays coarser that way: 3,920 pixels is the most |
| Thin streaks or strips are right from the review camera and thin out as the camera turns | the material turns them to the camera, and they were recorded turned to the review camera. `look` marks such layers | put the review camera where players will stand, or make that layer sprites in Niagara (`limits.md`) |
| A bright middle where many see-through layers overlap is darker in Studio | Roblox blends where Unreal adds (`how-it-works.md`, 3) | accept it, or `build --exposure 0.3` for the whole effect |
| Soft edges broken into dots | a see-through surface on a part with `Transparency` 0 | the kit sets 0.02 for see-through layers; check that the layer's material isn't marked opaque or masked in Unreal |
| A layer missing in Studio | left out with a note (a ribbon, a light, a screen trick), or never alive in the take | read `look`'s notes; `bake --first --frames` to cover when it lives |
| Everything shifted or mirrored | a `--scale` or axis change by hand | Unreal (x ahead, y right, z up) becomes Roblox (y, z, -x) times the scale; don't mirror |
| Layers in the wrong order as the camera moves | Roblox sorts see-through things by the middle of their part | skip or merge the layer that passes through; make the inner one solid if it is nearly so |
| Flashes of an empty or white picture during the first play | a picture's or mesh's first showing costs a moment | `run:warm()` before the first play |
| The first frames of a take differ from Unreal's editor | a fresh editor's first frames aren't ready; the plugin runs the take once unseen first | nothing: it is why `bake` takes two passes |

## Setup and running

| Seen | Cause | Do |
|---|---|---|
| `setup`: "The plugin didn't build" | Visual Studio's C++ tools missing or too old for the engine | install Visual Studio with "Game development with C++", then `setup` again. The whole log is `<home>/build.log` |
| "Unreal ended before it ran the job" | the project didn't open unattended (a missing plugin, a version question, shaders compiling for the first time) | open the project once by hand, close it, try again. Its log is in the project's `Saved/Logs` |
| `/Game/...` turns into `C:/Program Files/Git/...` | Git's shell on Windows rewrites paths that start with a slash | n2r.py turns it back; or `MSYS_NO_PATHCONV=1` in front |
| "There is no project at ..." with a path cut at a space | a path with spaces not in quotes | quote it. Unreal itself cuts a script's path at its first space, which is why the work folder moves to `C:/n2r` when the home folder has one |
| `look`: "nothing showed on black" | the system needs a parameter set, or only draws ribbons or lights | check it in the editor; see `limits.md` |
| `grab`: "Studio's window never showed the stage" | `shared.N2R.Film` wasn't run while it waited, Studio is minimised, or the screen is asleep | start `grab` first, then `Film`; wake the screen. Studio goes on drawing behind other windows, but not minimised and not with the screen off |
| `grab`: moments missing | Studio was busy for a moment | run `grab` and `Film` again: it fills in only what is missing |
| The loader line errors with "CreateEditableImageAsync" | it was run in a Play, or the kit's folder is gone (a Studio update clears its content folder) | run it in Edit; `push` again |
| `Publish`: "NotAllowed" | through the MCP server, the assistant's permissions don't include creating assets | allow it in Studio's Assistant permissions, or run the same line in the command bar |
| `Publish`: "ContentRejected" | moderation turned a page down | stop, look at that page, and tell the account's owner before trying anything else |

## A check that can't fail proves nothing

Before trusting a good number, make sure the comparison can fail: skip a layer on purpose and see the number get worse. A film of a black room compared with another black room is a perfect match.
