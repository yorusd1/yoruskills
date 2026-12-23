---
name: roblox-anime-wardrobe
description: Build Roblox characters from reference images or original designs in a chosen visual style and clothing depth. Use for tailored and UV-painted outfits with separate heads (Method 1), or per-part 3D reconstruction on classic block R6 (Method 2), fitting and Studio delivery.
---

# Roblox Character Workshop

## Set the brief before making images

Read the user's instructions and prior decisions for this batch. Ask for the missing choices together. An attached image alone leaves design intent open. Ask explicitly, **“Do you want this character as shown in your reference, or a new original character in a similar style?”** A user who already specified either direction has answered.

| Choice | What it changes |
| --- | --- |
| Design intent | For **as shown**, carry the reference’s face, silhouette, color placement and signature garments through all views, including requested changes. For **original**, agree on what can stay recognizable, such as the character archetype, a hair silhouette or the visual language of a show. Invent a distinct face, costume construction, motifs and supporting details. Use the resulting concept as the identity reference for every part. |
| Method and rig | **Method 1** uses a fitted rig and locally modeled clothes, UV-painted after modeling, plus a separate head workflow. The production baseline is classic block R15. A requested Method 1 R6 adaptation uses a measured R6 rig and its actual joints. **Method 2 is currently classic block R6 only** and reconstructs head, torso and unique limbs separately. If a request combines Method 2 with R15, offer Method 1 on R15 or Method 2 on R6 and let the user choose. |
| Visual style | Ask what the surface should look like. Examples include matte anime paint, toy-like flat color, or game-realistic Roblox materials. Match how the reference handles shadow, edges and material response. Style and clothing depth are independent choices. |
| Clothing depth | **Simple** favors paint for shallow seams and folds, with a few forms needed for the silhouette. **More depth** models lifted edges, cuffs, straps, segmented plates or overlapping cloth where the drawing shows their attachment. Name which details will project, how far, and which side or back view shows them. Both options retain the chosen rig proportions. |

For a fresh brief, a single follow-up can be “Which method and rig, which visual style, and do you want simpler clothing or more modeled depth?” Omit choices already resolved. If a redesign drifts, revise the full-body concept before generating dependent parts. Preserve accepted characters when the user asks for changes to others in a batch.

## Design and providers

1. Generate the full-body front, both true profiles and back **before** new 3D work. Use the measured block rig as a shape guide and the selected reference or original concept as the design guide. Register scale, ground line, face direction and anatomical left/right across the views. Reuse the chosen concept for subsequent revisions.
2. Choose the 2D and 3D providers independently. Honor an explicit image generator, otherwise use GPT image generation when available. If unavailable, use the user's chosen fallback or ask which image model they want. Preserve prompt, ordered references and untouched output. The guide covers GPT, a user-selected Replicate model and manual image handoff. [2D provider options](references/image-providers.md)
3. The user chooses how 3D reconstruction is done. Accept a textured mesh, provide the views for a manual conversion, or use the requested service and access route (for example Tripo Studio through Chrome MCP, or a chosen Tripo or Meshy API). Keep the selected service, account, model and target explicit. For paid work, count the unique jobs, check the current quote against the authorized scope and cap, and look up an uncertain submission by receipt before retrying. Historical prices and triangle counts are examples.
4. Follow the chosen construction workflow. [Method 1 · Tailored body and UV paint](references/method-1-tailored.md) · [Method 2 · Separate R6 parts](references/method-2-r6.md)

## Verify the deliverable

Compare the assembled mesh with its approved concept at the same scale in front, both profiles and back. Use a moving camera and a pose that exposes the garment returns. Inspect at gameplay size and close up. A front match can hide a flat helmet, disconnected waist or cape that touches the legs. Compare face and hand midtones under the same light. Determine whether an unwanted highlight is in the albedo or follows the light before changing the shader.

Open the saved destination file, preload the actual MeshPart instances in Studio, and inspect visible paint in Play. Check the native joint frames, attachment owners, pose clearance, skin and sole coverage, and any provided fitting-room controls. For a portable Studio kit include the dependencies and installer used by the place. For published assets verify the authorized hosted content from a clean client.

When making-of material is requested, preserve the original-design production record separately from earlier replica studies. Save selected and superseded art, raw 3D sources, local repairs and the final rigs under distinct names. Label real interface recordings, Studio playtests and offline renders. When a 3D service was used, record its interface during the actual job, save the model ID of each unique source and list mirrored reuse. Say which shots show the service's raw output and which show the fitted model with local repairs.

[Lessons from one painted R15 wardrobe](references/wardrobe-lessons.md) documents one finish with its measurements. Its settings apply when that finish is requested.
