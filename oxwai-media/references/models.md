# Model catalog & selection guide

The model list is **never hardcoded here** — the live catalog is the single source of truth (new models appear automatically): `GET /api/v1/models?type=media` when authenticated with the API key (what `oxwai models` uses when a key is set), or the public `GET /api/store/models` otherwise. This file tells you how to read it and how to choose.

## Reading the catalog

```bash
node scripts/oxwai.mjs models          # quick: one id per line (type=, series=, eco, cost)
node scripts/oxwai.mjs models --json   # full catalog
node scripts/oxwai.mjs estimate -m <id> [-p resolution=...] [-p duration=...]  # params-aware cost estimate
```

Each media-model entry in the JSON carries:

| Field | Meaning |
|---|---|
| `id` | The exact string to pass as `-m` |
| `taskBased` | **Which command to use**: `true` → `task` (async, poll), `false` → `gen` (sync). Do not guess by model type — both exist inside every family |
| `params` | **The engine parameter contract** — every accepted key, its allowed values (`enum`) / range / default / required |
| `inputFiles` | Input-file slot contract — the param keys that take URLs / data URLs (e.g. `image_urls`), with `multiple` / `max` / `enforce` constraints |
| `modes` | Supported input modes (e.g. text-to-image vs image-to-image; text-to-video vs image-to-video) |
| `capability` | Boolean feature flags for inference: `textToVideo` / `imageToVideo` / `firstFrame` / `lastFrame` / `referenceImage` / `referenceVideo` / `referenceAudio` / `outputAudio` |
| `limits` | Hard constraints (max duration, max resolution, batch size, …) |
| `cost` | Credits pricing. Some models are priced in tiers (per resolution / duration combination) — read the price table instead of assuming a flat number |
| `costDetail` | The pricing math behind `cost`: `baseUnit` (`perOutput` / `perOutputSecond`), resolution-conditioned `tiers`, and `additives` (per extra input / per input-second). Absent (`null`) on eco models |
| `ecoChain` | Present only on `-eco` models: the per-channel pricing chain (each channel with its own rates). The chain picks the cheapest available channel at runtime — pricing is dynamic |
| `userLevel` | Minimum account level required (403 errors usually mean this) |

The catalog is authoritative for parameter names, enums, input slots, and advertised limits, but it can still overstate a text limit enforced upstream. Use `gen`/`task --dry-run` for local validation. When a verified service limit is missing from the catalog, pass `--max-prompt-chars <n>`; if the service still rejects a prompt with an opaque 400, shorten it materially instead of spending another call to isolate the exact limit.

Grouping/filter metadata (`seriesId`, `vendor`, `type`) is included for browsing; `type` values map to the families below.

## Model families (`type` field, by generation intent)

| User wants | `type` | Typical taskBased |
|---|---|---|
| An image (text→image, image→image, editing, GIF) | `image` | mixed — check the field |
| A video clip (text→video, image→video, first/last-frame) | `video` | usually `true` |
| Spoken audio / voiceover | `tts` | usually `false` |
| Music | `music` | mixed |
| Sound effects / audio | `audio` | usually `false` |
| Speech-to-text transcription | `asr` | usually `true` |
| Digital human | `digital_human` | `true` |
| Utilities (upscale, remove-background, …) | `tool` | mixed |

The "Typical taskBased" column is only a prior — the `taskBased` field on the entry is authoritative. When a user's request could match several families (e.g. "animate this photo" = image-to-video), the family is implied by the output medium they describe.

## How to choose within a family

1. **Match the input mode first.** If the user supplies a reference image, the model must support the image-input mode — check `modes` and the `capability` flags.
2. **Then trade quality vs cost — with the eco check.** Within one family, never eyeball a `-eco` twin: run `estimate` for both variants at the planned resolution/duration and show the user the estimated difference (eco pricing is dynamic; label everything an estimate). Prefer the smallest resolution/duration tier that satisfies the user (e.g. short social clip → lower tier; hero asset → top tier).
3. **Respect `limits`.** Duration/resolution/batch caps are engine-enforced; don't request beyond them.
4. **When the user doesn't care**, follow the full selection procedure — infer capabilities, recommend or decide, offer to persist the confirmed plan — in [model-selection.md](model-selection.md).

## Common param shapes

Exact keys always come from the model's own `params` contract — never guess. That said, these shapes recur across the catalog:

- `prompt` — the text prompt (required almost everywhere)
- input-file slots (`image_urls`, …) — the exact key names come from the entry's `inputFiles` field; values are public URLs or base64 data URLs
- `size` / `ratio` / `resolution` — dimensions (e.g. `1024x1024`, `16:9`, `1080P`); value format is per-model
- `duration` — seconds, for video/audio models (tier-priced on some models)
- `voice` / `speaker` — voice selection for TTS
- `seed` — optional, for reproducibility where supported

If a param you want to pass is not in the model's `params` contract, drop it — passing unknown keys may fail the call.

## Prompting quick reference

- **Images:** subject + framing (close-up / wide / top-down) + lighting + color palette + style + medium. One unified mood beats a checklist of adjectives.
- **Video:** describe the shot like a camera operator — subject action, camera move (push in / pan / orbit / handheld), speed, lighting/atmosphere. Image-to-video: describe the *motion*, the input image already carries the scene.
- **TTS:** pass clean readable text; wrap emphasis with punctuation rather than markup unless the model's contract says otherwise.
