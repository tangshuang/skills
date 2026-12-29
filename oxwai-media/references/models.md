# Model catalog reference

The model list is **never hardcoded** — the live catalog is the single source of truth (new models appear automatically): `GET /api/v1/models?type=media&client=agent` when authenticated with the API key (what `oxwai models` uses — the **agent projection**), or the public `GET /api/store/models` otherwise (the CLI compacts it to the same shape). This file tells you how to read it; how to choose is the interaction protocol in SKILL.md plus the heuristics in [model-selection.md](model-selection.md).

## Reading the catalog

```bash
node scripts/oxwai.mjs models                          # quick list, one line per model
node scripts/oxwai.mjs models --type image,image_tool   # family + its processing tools (comma-separated --type)
node scripts/oxwai.mjs models --json                   # agent projection — ≈10× smaller than the raw catalog; a family dump is readable whole
node scripts/oxwai.mjs estimate -m <id>[,<id>...] [-p key=value]...   # params-aware quote (pricing is NOT in the projection)
```

The CLI always serves the **agent projection** (`client=agent`): pricing tables (`ecoChain`, `costDetail`), merchandising grouping (`series`), and UI copy keys (tagged `name` / `label` / `placeholder` / `enum_labels`; `desc` is kept, monolingual) are stripped to keep the LLM context small. Everything you need to pick a model and build params is there; everything priced goes through `estimate`.

Each media-model entry carries:

| Field | Meaning |
|---|---|
| `id` / `name` / `description` | The exact string for `-m`; display name; one-line positioning |
| `type` / `vendor` | Grouping — `type` maps to the families below (`series`/`seriesId` are not in the projection) |
| `taskBased` | **Which command to use**: `true` → `task` (async, poll), `false` → `gen` (sync). Do not guess by model type — both exist inside a family |
| `params` | **The engine parameter contract** — every accepted key with `type`, allowed values (`enum`) / range (`min`, `max`) / `default` / `required`, and a `desc` (monolingual in the projection) that may state a prompt cap |
| `inputFiles` | Input-file slots — the param keys that take URLs / data URLs, with `type` (image / video / audio), `multiple`, `max` |
| `modes` | Supported input modes: `key`, the `fileFields` each consumes, `required` / `disabledFields` (labels are not in the projection) |
| `capability` | Boolean flags: `textToVideo` / `imageToVideo` / `firstFrame` / `lastFrame` / `referenceImage` / `referenceVideo` / `referenceAudio` / `outputAudio` |
| `limits` | Hard constraints: `allowedResolutions`, `allowedAspectRatio`, `durationRange`, `maxReferenceImages` / `Videos` / `Audios`, … |
| `cost` | Pricing **summary** (`min` / `max`) for shortlisting only — not in the projection as tables; quote with `estimate`, never from the catalog |
| `referencePromptFormat` | How to reference input files inside the prompt (e.g. `@图1`, `<Image 1>`) |
| `userLevel` | Minimum account level required (403 errors usually mean this) |

Text fields (`description`) may be trilingual — `<zh-CN>…</zh-CN><zh-HK>…</zh-HK><en-US>…</en-US>`; read whichever language you need. Enums are case-sensitive and per-model (`1K` on seedream, `1k` on minimax-h3-image; `480p` or `480P`), so always copy the exact value.

## Model families (`type` field, by generation intent)

| User wants | `type` | Typical taskBased |
|---|---|---|
| An image (text→image, image→image, editing) | `image` | `false` (minimax-h3-image is `true`) |
| A video clip (text→video, image→video, first/last-frame) | `video` | `true` |
| Spoken audio / voiceover | `tts` | `false` |
| Music | `music` | `true` |
| Sound effects / audio | `audio` | `false` |
| Speech-to-text transcription | `asr` | `true` |
| Digital human | `digital_human` | `true` |
| Utilities (upscale, remove-background, erase, watermark, voice separation) | `tool` | mixed |

The "Typical taskBased" column is only a prior — the entry's `taskBased` field is authoritative. When a request could match several families ("animate this photo" = image-to-video), the family is implied by the output medium described.

**Processing tools and surface values.** `--type` accepts comma-separated values — `models --type image,image_tool` returns the image models plus the image-processing tools (remove-background, erase-image, upscale-image); likewise `video,video_tool` (upscale-video, erase-subtitle, …) and `audio_tool` (separate-voice, …). `image_tool` / `video_tool` / `audio_tool` are **surface** values, not model types: they select the entries surfaced at the canvas tool entries — a tool model's `type` is always `tool`, and a few digital-human entries surface there too (infinitetalk-fast at `image_tool`, lip-sync at `video_tool`), so read each entry's `params` / `inputFiles` before use. The CLI splits a comma-separated `--type` into one request per type and merges the results, so it works whether or not the server supports the comma syntax itself; without a key the public catalog is filtered locally the same way. Tool models take their input in the `inputFiles` slot as a **public https URL** — a base64 data URL is rejected with HTTP 400 (verified on remove-background / erase-image; generation models still accept data URLs), so a local file must be reachable at a URL before a tool can process it.

**Task → tool recipe.** Resolve the tool entry live — `models --type image_tool --json` (API form `GET /api/v1/models?type=image_tool&client=agent`); ids drift, never hardcode — then run it with `gen` (`taskBased` per entry):

| Request | Model | Key params |
|---|---|---|
| 去背景 / remove background | `remove-background` | `scene`: `general` / `human` / `product` |
| 擦除 / erase objects, text, icons | `erase-image` | `scene`: `selected_area_erase` + `area` (normalized {topLeftX, topLeftY, bottomRightX, bottomRightY}) or `maskUrl` (black-white mask, white = erase) · `full_screen_text_erase` (all text, `eraseText` narrows) · `full_screen_icon_erase` |
| 高清放大 / upscale image | `upscale-image` | read the entry's `params` |

## Common param shapes

Exact keys always come from the model's own `params` contract — never guess. These shapes recur:

- `prompt` — the text prompt (required almost everywhere)
- `aspect_ratio` / `size` / `resolution` — dimensions; the value format is per-model (`9:16`, `1024x1024`, `1K`, `480P`)
- `duration` — seconds, for video/audio models (tier-priced on some)
- `mode` — the input mode on multi-mode models (matches a `modes[].key`)
- `voice` / `speaker` — voice selection for TTS
- `seed` — optional, for reproducibility where supported
- `n` / `max_images` / `sequential_image_generation` — output count: leave at a single output; more only when the user explicitly asks (SKILL.md → Important rules)

A param not in the model's `params` contract must be dropped — unknown keys fail the call.
