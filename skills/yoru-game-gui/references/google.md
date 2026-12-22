# Optional Google image adapter

The skill works with any image model. For Nano Banana 3 on the Google API, this package includes a dependency-free Node.js 20+ helper. Run it from the skill folder. Use a fresh directory name beneath an existing output folder.

1. Write a UTF-8 `brief.txt` with the art direction and safe zones. Use `--mode concept` for a screen study or `--mode alpha` for a transparent cutout. Optional `--ref` takes local PNG, JPEG or WebP files in the order mentioned in the brief. Only supply artwork you have permission to send.
2. Preview locally. These commands neither send the brief nor read an API key.

```sh
node scripts/google.mjs --self-test
node scripts/google.mjs --prompt brief.txt --out concept-01
node scripts/google.mjs --mode alpha --ref concept-01/layer_00.png --prompt icon.txt --out icon-01
```

3. For a split, use one approved PNG. Write `layers.txt` with three to six nonempty lines, one part per line from back to front. The first line describes the clean filled-in base. A four-part example follows.

```text
An empty courtyard with all menu elements and figures removed
The glass card including its gold edge, empty inside
The floating crystal, isolated without its glow
The light streak and tiny sparks, with no crystal or letters
```

```sh
node scripts/google.mjs --mode layers --ref concept-01/layer_00.png --prompt layers.txt --aspect 16:9 --size 2K --out split-01
```

Match the original aspect ratio. The helper requests aligned full-size PNGs and leaves the base opaque. Keep labels, values and hit areas in the UI code. For more parts, work on one component at a time.

4. To send one request, review the dry run and current [Google pricing](https://ai.google.dev/gemini-api/docs/pricing), confirm the cost is authorized, set `GEMINI_API_KEY` privately in your environment, then repeat the chosen command with `--run`. Never put a key in a prompt or project. Network interruptions can leave billing uncertain. Check provider history before retrying.
5. Inspect `check.json` and the numbered PNGs. Exit code 2 flags a count, PNG, aspect, dimension or channel issue. Keep any valid results and investigate. A channel alone cannot prove a clean cutout. Stack from `layer_00.png` upward at the same origin, check black and white mattes, and toggle parts against the original. Repair edge halos, missing artwork and misregistration before rigging.

See Google’s [image generation and layer decomposition guide](https://ai.google.dev/gemini-api/docs/image-generation#layer-decomposition) for the supported sizes, ratios and REST format.
