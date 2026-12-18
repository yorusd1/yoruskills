# What it can't take over, and what to do instead

`look` and `bake` print a note on every layer one of these applies to. Tell the person which ones their effect touches before they count on the result.

## It records one take

The kit plays back exactly what happened in Unreal with that seed, every time. So:

- **Nothing reacts to the game.** A beam that ends where it hits, particles that bounce off the map, an effect that follows a bone: all are recorded as they were in Unreal's empty scene. Bake the effect in the shape it has in the game (its length, its floor) or bake a few takes and choose one when it plays.
- **Every cast looks the same.** Bake two or three seeds as kits of their own if that shows.
- **A held effect** is a start, a loop and an end out of one take: `look` finds the loop that closes best when an effect doesn't end, and the player loops between two frames (`in-a-game.md`).

## Renderers

| Niagara | Taken over? | Instead |
|---|---|---|
| Sprite renderer | yes | |
| Mesh renderer | yes | |
| Ribbon renderer | no | rebuild it as a mesh layer in Niagara, or as a Roblox `Beam` or `Trail` by hand |
| Light renderer | no | a `PointLight` on a part that follows the play list, by hand |
| Lightweight (stateless) emitters | no | turn them into ordinary emitters in the system |
| Decal, component and volume renderers | no | |

## Materials

Each surface is painted flat, by its own UVs, away from the effect. So a material comes out right when what it shows depends on the surface itself, and wrong when it depends on what is around it:

| The material | What happens |
|---|---|
| reads the scene behind it (scene colour, refraction, distortion) | sees black: the layer is left out or looks wrong. Skip it (`--skip`) |
| reads scene depth, or fades where it meets something solid (depth fade) | no fade: in Roblox the floor cuts it. Lift the effect a little or shorten the layer |
| reads where the camera is (camera vector, camera position, fresnel; `look` marks every such layer) | kept as the review camera saw it. Shading that follows the eye, a rim light, is right from there and close from nearby. A shape the material turns to the camera, a streak or strip that always faces the eye, stays turned to where the review camera stood and thins out from the side. Put the review camera where players will mostly stand (`eye` and `aim` in `effect.json`, before `bake`), or make that layer sprites in Niagara: sprites become cards that do turn |
| paints its two sides differently (`TwoSidedSign`) on a two-sided mesh | both sides get the front's paint |
| world position inside a material function, material layers | may come out wrong; compare that layer alone |
| `ParticleRandom` together with a picture sheet (sub-images) | the random value may pick another cell than in the original |
| mesh flipbooks, meshes that turn to face the camera | not taken over |
| lit materials | lit once, by the plugin's plain sun and sky (`sun`, `sky` in the settings); in Roblox they no longer react to light |

## The project's look is not the effect

Bloom, exposure, colour grading, fog and anything else the project's post-processing adds are not in the take: the plugin films the effect alone, on black, through the project's film curve (or none, `--curve plain`). An effect that was built to be seen with a strong bloom looks plainer without it in both films.

In Roblox the glow comes back through the place's own `BloomEffect`: white in a kit stands for a light of 2.56, well over the usual threshold. A place with no enabled `BloomEffect` still gets a bloom of Roblox's own on every surface brighter than 2. Cards (sprites) are drawn after the bloom and never glow by themselves, so an effect made only of sprites doesn't bloom in Roblox at all.

## Size and cost

- A sprite hundreds of metres wide is a trick with the screen (a tint, a flash over everything), not a thing in the world: it is left out, and so are layers named with `look --without`. A flash over the whole screen is better done in the game as a full-screen frame.
- A mesh in Roblox holds 20,000 triangles at most and a picture is 1024 pixels a side at most; the builder cuts both, but a very fine mesh with very large triangles needs a smaller tile.
- Fluid simulations, GPU-only data interfaces and anything a sim cache can't record are not taken over. GPU emitters were not tried.
- See-through things in Roblox are sorted by the middle of their part, not by pixel. Soft layers that pass through each other can change order as the camera moves.

## Not tried yet

Macs, Unreal versions other than 5.8, GPU emitters, systems with user parameters set from the game (they run at their defaults), and effects longer than a few hundred frames (they work in principle; the kit grows with every frame).
