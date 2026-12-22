---
name: yoru-game-gui
description: Design original game GUI concepts, separate artwork into editable layers, and implement interactive menus, HUDs and animated titles. Use for Roblox, web game prototypes or other game engines, including futuristic glass cards, paper with pixel edges, minimalist fantasy and YorusPhoto artwork.
---

# Yoru Game GUI

Turn the user's design brief into the requested stage of a working interface. Follow their target engine and art direction. Keep each graphic, changing value and hit area independent enough to edit or animate on its own.

## Pick three things separately

Read the project, references and existing controls first. Infer clear choices. Ask only when an unresolved choice actually changes the work.

| Choice | Options | Example |
|---|---|---|
| Look | Futuristic, Paper pixel, Minimal fantasy, or a supplied direction | Paper pixel |
| Movement | Burst, Unroll, Orbit, or user-authored timing | Orbit |
| Still art | Any chosen image model or an existing art source | Nano Banana 3 through the Google API |

When undecided, start with Futuristic + Burst for high-energy combat, Paper pixel + Unroll for nautical adventure, or Minimal fantasy + Orbit for contemplative RPGs. Treat those pairings as starting points. Preserve a requested mix, including animated paper over futuristic graphics or quick reveals on fantasy panels. Respect a request for no motion.

For an immediate interactive audition, open [the offline lab](assets/lab.html) in a browser. Use it as a teaching sample. Adapt the project’s own layout and assets in production.

## Make the concept

1. Identify the player's decision, the action to emphasize, what must remain visible in the world, and the smallest supported screen. Decide where a controller or thumb will start. Inventory the existing states, bindings and permission to change the project.
2. Read [art direction and still prompts](references/directions.md). Choose one difficult representative screen. Generate the requested concept art through the user's chosen image tool or API. Give the tool the visual brief, intended aspect ratio, permitted references and exact required copy. Keep references to composition, materials and character proportions separate. Check spend before billable work. Respect requests to see concepts first and stop for a pick when asked.
3. The optional [brief builder](scripts/brief.mjs) writes editable, provider-neutral prompts and a sample layer plan without a network call. For example, run `node scripts/brief.mjs --look paper --motion orbit --game "Sky Couriers" --screen "Relic inventory" --out ./relic-study` from the skill directory, using a fresh workspace path for output. Tailor the resulting files to the actual project.
4. The recommended Google route is in [google.md](references/google.md). If another image provider is selected, use its native tools with the same brief. Do not silently switch providers. If no image backend is available, still deliver the prompts, layout and requested independent work. Clearly distinguish a proposed concept from an image actually made.
5. Judge the output at play size. Check the silhouette, title and cost, text contrast, character proportions and open space. Correct an actual problem before multiplying a direction across screens. Record the chosen palette, typography, material, corner treatment and icon family so the next screen belongs to the same game.

## Build a live screen

1. Follow [separation and implementation](references/assembly.md). Make a clean world, optional character, soft occlusion, window shape, texture, edge trim, icons, typography, progress fill, selection and effects. Reconstruct covered art. Keep changeable values in the runtime. Give each movable part a parent, bounds, pivot, draw order and input behavior.
2. Draw or refine any asset by hand using [the YorusPhoto workflow](references/yorusphoto.md) when requested. For a title, first approve the still mark on its actual menu, then separate the pieces that move. Keep isolated artwork and authored paths beside the timed project.
3. Implement real controls and transitions in the target runtime. Read [motion recipes](references/motion.md) for the chosen style. Make selection, focus, press, cancel, loading, empty or unavailable states visible where appropriate. Replaying or skipping an entrance must never trigger a purchase, roll or reward.
4. For a screen family, make one reusable component from the approved example and test it with long labels, low currency and a new icon. List the remaining routes from the user’s scope. Reuse components and state across pages without flattening the menu. A browser proof and a native engine build are separate deliverables.

## Prove the result

- Exercise the actual transitions. Change a selection and a count. Toggle scenery while the animation is moving, leave the UI active and change a control again. Keep the toggle as a debug or teaching feature. Use a grid, quiet solid color or an empty engine scene. Never hide the whole GUI to remove the background.
- Test keyboard, pointer, touch and controller paths appropriate to the project. Check safe insets, gesture areas, HUD overlap, clipping, tap targets, interrupted openings, rapid back, reduced motion and quality settings. Say which were simulated and which were run on physical devices.
- Deliver the requested concept, editable sources, layer map, running build, example controls and relevant before/after captures. Name the actual model and host used, any costs, known shortfalls and remaining approvals. Keep keys, personal files and unrelated projects out of shareable copies.
