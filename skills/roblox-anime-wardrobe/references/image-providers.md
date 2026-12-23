# Choosing a 2D image generator

Use the user's explicit 2D generator choice first. Otherwise use GPT image generation if it is available. If GPT is unavailable, use the user's previously selected fallback. If they have yet to choose, ask which service and exact model they want. A provider named as an example remains an example. The user chooses the 3D reconstruction service and access route independently for the head or for Method 2’s detached parts.

For design views, anchor the body profiles and back to the approved full-body front. Anchor the separate head views to the approved head front. For Method 2, anchor each isolated part to the selected concept or its tight crop and the matching block guide. For Method 1 body and garment paint, send one edit per UV atlas with ordered inputs of target layout (or approved atlas for a revision), registered edge guide, and outfit reference. The four body views can share one reference image. Keep the untouched native output, ordered input files, prompt, dimensions and model/version when available. Supply seeds, masks or transparency only when supported.

With a two-image limit, combine the edge cues with the layout at their original UV coordinates and supply the outfit reference as the second input. With a one-image editor, edit that registered guide and describe the inspected design in the prompt. Record that the reference was conveyed in text. When direct visual conditioning on the design is essential, use a supported multi-image editor selected by the user. A text-only model cannot perform the UV-guided edit.

## GPT with image tools

In a GPT host with image generation, invoke its image tool directly. Attach the approved design and any view or face chart guides as actual image inputs. In Codex use the installed imagegen skill for the available tool's exact arguments. The built-in route requires no API key. Request the intended paint and views in the prompt, copy each accepted image into the project, and validate its size, alpha if required, UV coverage and orientation. Check the actual returned bitmap for unwanted grids, labels or checkerboards.

If the user chooses the OpenAI API, use their selected available GPT Image model and the official Images SDK or the host's installed image CLI. The Python SDK reads `OPENAI_API_KEY` from the process environment. Generate from text with `client.images.generate(model=selected, prompt=brief)`; edit with `client.images.edit(model=selected, image=opened_references, prompt=brief)`. Pass the opened binary reference file(s) supported by that model and write `base64.b64decode(result.data[0].b64_json)` as the returned image format. The API's supported transparency and size options vary by model. [OpenAI image generation guide](https://developers.openai.com/api/docs/guides/image-generation)

## Replicate

For a live submission, read the selected model's current API schema for exact field names, enums, supported reference count, output format and output shape. The offline dry run checks local files and model-name syntax. Model availability and accepted input values are verified online at submission. Use `owner/name` for an official model and `owner/name:full_version_id` for a versioned model. The adapter uses the named-model prediction endpoint for the first form and the versioned predictions endpoint for the second. [Prediction endpoints](https://replicate.com/docs/topics/predictions/create-a-prediction/) · [Schema and API reference](https://replicate.com/docs/reference/http)

**Example when the user selects Nano Banana 2.1.** Its official model identifier is `google/nano-banana-2.1`. Its `image_input` is an ordered array and it supports PNG output. Put the following in a local `request.json` beside the three named images. Replace the brief and references with those for the current paint pass. [Nano Banana 2.1 inputs](https://replicate.com/google/nano-banana-2.1)

```json
{
  "prompt": "Paint the fitted jacket on the UV layout in image 1. Match the registered edge cues in image 2 and the approved four-view outfit in image 3. Continue the left sleeve band across its seam and through the cuff return. Preserve island positions and aspect ratio. Return the matte base-color atlas.",
  "image_input": [
    {"$file": "jacket-layout.png"},
    {"$file": "jacket-edges.png"},
    {"$file": "outfit-four-views.png"}
  ],
  "aspect_ratio": "1:1",
  "resolution": "2K",
  "output_format": "png"
}
```

From the skill directory, run the offline check with Python 3.10+. It reads the input file and reference signatures without using the network, checking a token or creating the output directory.

```text
python scripts/replicate_images.py --model google/nano-banana-2.1 --input work/request.json --out work/jacket-atlas --dry-run
```

For a requested generation, set `REPLICATE_API_TOKEN` locally through the shell environment or secret manager and repeat the command without `--dry-run`. Keep credentials outside the prompt, JSON and repository. Local `$file` references resolve relative to the request JSON. The helper uploads the selected PNG, JPEG or WebP files to Replicate and substitutes their file URLs in the same positions. Supply any other supported model options as its own JSON fields. [Reference file inputs](https://replicate.com/docs/topics/predictions/input-files)

Use a separate output directory for each independent pass. The adapter writes `prediction.json` with the ID, available model/version, status and final image checksums. It validates the returned raster format and saves the original bytes under the matching extension. For an object response with image URL(s) in a named top-level field, add `--output-key FIELD`. On interruption, resume the same prediction. If creation returned no ID after a network error, check the Replicate dashboard for the job before starting another prediction.

```text
python scripts/replicate_images.py --resume EXISTING_PREDICTION_ID --out work/jacket-atlas
```

Downloads happen as soon as the prediction succeeds. API output files normally expire after an hour. For deployment-specific endpoints, custom outputs, or storage outside Replicate's delivery domain, use the official SDK/model API example and return the same local files. [Prediction lifecycle](https://replicate.com/docs/topics/predictions/lifecycle) · [Output retention](https://replicate.com/docs/topics/predictions/data-retention)

## Other APIs, local models and manual image tools

Translate the brief to the explicitly chosen service's generation/edit fields, attach the same approved references, and save the resulting image files into the same project slots. If the user runs a model manually, provide the brief, view labels and ordered references, then ingest their exported images. Run the same face, seam, silhouette, matte and Studio checks after handoff. The 3D workflow can continue from already approved image assets even if no image-generation service is connected.
