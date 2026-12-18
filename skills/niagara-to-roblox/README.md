# niagara-to-roblox

A skill for Claude that brings a finished Unreal Engine Niagara effect into Roblox Studio so that it looks the same there, and proves it with a side-by-side film through the same cameras.

It doesn't convert anything, because nothing can be converted: Roblox has neither Niagara's materials nor its particles. It records what every layer of the effect really looked like and where it really was, frame by frame, and plays that back as real meshes and cards in real 3D. Nothing is flattened into one flipbook.

```
python scripts/n2r.py setup --project "D:/Projects/MyGame/MyGame.uproject"   once
python scripts/n2r.py look /Game/VFX/NS_Blast                                what it is made of, a contact sheet
python scripts/n2r.py bake blast                                             every layer, every frame
python scripts/n2r.py build blast                                            meshes, pictures, a play list
python scripts/n2r.py film blast                                             Niagara's own film, two cameras
python scripts/n2r.py push blast                                             into Studio's content folder (no upload)
python scripts/n2r.py grab blast cast                                        films Studio through the same camera
python scripts/n2r.py compare blast                                          numbers, a video, the worst moments
```

In a game, one module plays the kit:

```lua
local Player = require(ReplicatedStorage.NiagaraKits.Player)
local run = Player.new(Player.kit(ReplicatedStorage.NiagaraKits.Blast))
run:warm()
run:place(CFrame.new(position))
run:play()
```

**Needs**: Windows, Unreal Engine 5 (made and tried on 5.8), Visual Studio's C++ tools, Python 3.9 or later with `numpy scipy pillow opencv-python windows-capture`, and Roblox Studio.

**Doesn't touch your project**: the Unreal plugin works on a copy of the system in memory, in an editor nobody sees. Nothing is uploaded to Roblox until you say so.

**Honest limits**: it records one take, so nothing reacts to the game while it plays. Ribbons, light renderers, distortion and materials that read the screen behind them are not taken over; the tool names every layer it can't take. `references/limits.md` has the list.

`SKILL.md` is the method as Claude follows it. `references/how-it-works.md` explains why each step is there, with the numbers that were measured.

## Install

Copy this folder into your skills folder (`~/.claude/skills/niagara-to-roblox`), then ask Claude to bring a Niagara effect into Roblox.
