# Using a kit in a game

## Getting it into the place

A preview reads its pictures and meshes from Studio's own content folder. That works only in Edit on that computer: a Play, a saved place or another person sees nothing. A game needs them as Roblox assets.

```lua
shared.N2R.Publish({ Yes = true })
```

run in Edit, uploads every page and mesh of the previewed kit, one at a time, straight from Studio (`AssetService:CreatePlatformContentAsync`): no API key, no browser. Roblox admits only so many uploads a minute, so a call works for four minutes and says how far it got; call it again until it says DONE. What is sent is remembered in the place, so nothing is sent twice. Options: `Name` (what the assets are called, with a number), `Creator` and `Group = true` for a group's experience, `Seconds`.

Before calling it:

- **Ask the account's owner.** It creates assets on the account that is signed in to Studio, several hundred for a large effect. A yes to one effect is not a yes to the next.
- **Look at the pages** in `<work>/<name>/kit/`. They are what moderation sees. Anything that could read as something it isn't, don't send. If a call stops with `ContentRejected`, or the account gets a moderation notice, stop all uploads and tell the owner.
- Through the Studio MCP server it needs the assistant's permission to create assets; the command bar always may.

When it is done, `ReplicatedStorage.NiagaraKits` holds `Player` (the module) and a folder for the kit: its play list, its meshes dressed with their pictures, and the cards' picture ids. `shared.N2R.Use()` plays that kit in the preview; film and compare it once more, because this is what the game will show. Then save or publish the place as usual. When the place is saved to Roblox, Studio packs each page's surface (a texture pack for each); for a kit with hundreds of pages that takes a while and can need a second save.

## Playing it

Effects are drawn on each player's own screen. The server decides that it happens, where and when, and tells the clients; a client plays it.

```lua
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Player = require(ReplicatedStorage.NiagaraKits.Player)

local kit = Player.kit(ReplicatedStorage.NiagaraKits.Blast)   -- read once
local run = Player.new(kit)                                   -- one copy, built hidden: keep it and use it again
run:warm()                                                    -- while the map loads

run:place(CFrame.new(position))                               -- the system's zero point; it faces -Z
run:play()                                                    -- once
```

| Call | Does |
|---|---|
| `run:play({ Done = function() ... end })` | plays once, then calls back |
| `run:play({ Loop = true })` | goes round the whole take |
| `run:play({ Loop = { 29, 83 } })` | runs in from the start, then goes round between these two frames: a held effect |
| `run:play({ From = 84 })` | plays from a frame to the end: the ending of a held effect, when it is let go |
| `run:play({ Speed = 1.5 })` | faster or slower |
| `run:play({ Follow = function() return part.CFrame end })` | moves with something each frame |
| `run:tint(Color3.new(1, 0.6, 0.3))` | multiplies its colours; white is as it was made |
| `run:show(12)`, `run:stop()`, `run:destroy()` | holds one frame, hides, takes it away |
| `Player.new(kit, parent, bright)` | `bright` 1 is as in Unreal; 1.3 is a third brighter |

One copy plays one cast at a time. For casts that overlap, keep a few copies and hand out one that is free. Building a copy is the dear part (every mesh of every frame is cloned once), so build them while a map loads, never at the moment of the cast.

## Glow

White in a kit stands for a light of 2.56, on purpose: what was hot in Unreal is hot in Roblox, and a `BloomEffect` in the place makes it glow, as Unreal's bloom did. What glows is set by that effect's `Threshold`. Note that a place with no enabled `BloomEffect` still gets Roblox's own bloom on every surface over 2, so a kit's hottest surfaces glow a little in an empty place too. The comparison films are made with bloom off on both sides; the glow in the game is the game's look to set.

Cards (sprites) are drawn after the bloom and never glow by themselves.

## What it costs, and how to make it lighter

The builder's last line is the cost: meshes, pages, and triangles in the busiest frame. A record of every frame is heavy by nature, so measure in the game on the weakest device it must run on.

- **Memory** is mostly pages: a page is 1024 x 1024, about 5 MB while fresh and 1.4 MB once Roblox has compressed it. A hundred pages are a lot for a phone.
- **Frame time** is mostly triangles in view and layers of see-through surface over each other.
- **Loading**: every page and mesh is a download the first time.

To cut, in order of how little it shows:

1. `build --every 2`: half the frames, each shown twice as long. Fast effects hide it well.
2. Coarser pictures: `bake --detail 0.5` (a quarter of the pages), or `--tile Layer=WxH` for one large soft layer.
3. `build --skip` layers that add little at game distance (far sparks, a faint second skin).
4. A shorter take: `bake --first --frames`.
5. A second, lighter kit of the same effect for low graphics settings, chosen when the effect plays. Bake it under another name (`look --name BlastLow`).

Keep kits out of memory until they can be needed: require the module and build the copies when a player can cast the effect, not for every effect in the game at start.

## Things Roblox does that an effect meets

- A surface is drawn from one side unless it is marked two-sided; the kit marks them as the Niagara material was.
- See-through things are sorted by the middle of their part. Two soft layers through each other can swap as the camera moves.
- The floor cuts whatever reaches below it; Niagara's depth fade isn't there to soften it.
- An effect at the hands of a first-person camera is seen from inside. Bake a take for that view if the game has one.
- `Lighting.ExposureCompensation` darkens or brightens everything; the player takes it back out for its own surfaces and cards when it is built, so build it after the place's lighting is set.
