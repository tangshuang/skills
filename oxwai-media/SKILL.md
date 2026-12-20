---
name: oxwai-media
description: Generate AI media — images, videos, TTS voiceovers, music, sound effects — through the Oxwai open API with a single API key. Use when the user asks to generate/create/edit an image, create/animate a video (text-to-video, image-to-video), synthesize speech or a soundtrack, or explicitly mentions Oxwai. Triggers on "生成图片", "画一张", "文生视频", "图生视频", "生成视频", "配音", "配乐", "音效", "generate an image", "make a video", "text to video", "image to video", "text to speech", "generate music", or any AI media generation request, even when no model is named.
---

# Oxwai Media

One API key, all media generation: images (text-to-image, image-to-image), video (text-to-video, image-to-video, async task-based), TTS, music, and sound effects. Usage-based billing in credits. Nothing is stored server-side — outputs are downloaded to local files immediately.

## Prerequisites

- `OXWAI_MEDIA_API_KEY` env var — create one in the Oxwai console; it starts with `ak_`.
  If it is not set, ask the user for it and explain how to export it. Do NOT proceed without it.
- `OXWAI_MEDIA_API_BASE` env var (optional) — service base URL; defaults to `https://www.oxwai.com`. If the user (or the integration docs) provides a different address, it must be set explicitly in the environment.

## Pick a runner (once, at the start)

The skill ships three interchangeable runners with identical commands, flags, output format and exit codes. Detect what the machine has, use that one for the whole session:

1. Node.js >= 18 → `node scripts/oxwai.mjs ...`
2. Python >= 3.8 → `python3 scripts/oxwai.py ...`
3. Neither, but POSIX sh + curl exist → `sh scripts/oxwai.sh ...` — degraded fallback: **no `-p` flag** (pass the full params object via `--params-json '<json>'`), grep-level JSON parsing, non-base64 data-URL outputs unsupported. Only use when 1/2 are unavailable.

Detection: run `command -v node || command -v python3` — first hit wins; if neither exists, use the sh runner (verify `command -v curl`).

All examples below use the node runner — substitute the runner you picked.

## Workflow

1. **Pick a model.** Run `node scripts/oxwai.mjs models` for a quick id list. For an unfamiliar model id, run `node scripts/oxwai.mjs models --json` and read that model's entry: its `params` object IS the parameter contract, and it also carries modes, limits, and cost. See [references/models.md](references/models.md) for the model families and selection guidance.
2. **Choose sync vs async by the `taskBased` field.** In the catalog JSON every model entry carries `taskBased`: `true` → use `task` (returns a task id; the CLI polls to completion and downloads for you), `false` → use `gen` (returns results in one call). Do NOT guess by model type — the catalog mixes both (e.g. many image models are task-based).
3. **Build params.** Pass each engine param with repeatable `-p key=value` (values auto-parse as JSON) or one `--params-json '<json>'`. Reference images / audio inputs must be **public URLs or base64 data URLs** — if the user provides a local file, read it, base64-encode it, and pass a data URL (keep it reasonable in size). The input-slot keys (e.g. `image_urls`) come from the model entry's `inputFiles` field in the catalog.
4. **Generate, then deliver.** The CLI downloads every output to the output dir (default `./oxwai-outputs/`, override with `-o`) and prints each local file path plus the credits cost. Show the user the local paths (and the cost); embed/preview the files when the environment supports it.

## Commands

```bash
# List models (authenticated /api/v1/models?type=media when OXWAI_MEDIA_API_KEY is set,
# public catalog otherwise). --json = full catalog incl. per-model params contract.
node scripts/oxwai.mjs models [--json]

# Sync generation: images / TTS / music / sound / tools → prints saved file paths + cost
node scripts/oxwai.mjs gen -m <model> [-p key=value]... [--params-json '<json>'] [-o <dir>]

# Async generation: video / digital human → submits, polls, downloads automatically
node scripts/oxwai.mjs task -m <model> [-p key=value]... [--params-json '<json>'] [-o <dir>] [--no-wait] [--interval 5] [--timeout 1800]

# Resume polling a submitted task (e.g. after a timeout) and download outputs
node scripts/oxwai.mjs poll --task-id <id> [-o <dir>]
```

Examples:

```bash
# Text-to-image
node scripts/oxwai.mjs gen -m <image-model-id> -p prompt="a neon-lit alley in the rain, cinematic" -p size=1024x1024

# Image-to-video (reference image as public URL)
node scripts/oxwai.mjs task -m <video-model-id> -p prompt="camera slowly pushes in" -p image=https://example.com/ref.jpg

# Generate speech
node scripts/oxwai.mjs gen -m <tts-model-id> -p text="今天天气不错" -p voice=female-warm
```

(The `-m` values above are placeholders — always use real ids from `models`.)

## Error handling

The CLI exits non-zero and prints `[HTTP <status>] <code>: <message>` plus a hint. Act on it:

| Signal | Meaning | What to do |
|---|---|---|
| 401 / missing key | `OXWAI_MEDIA_API_KEY` absent or invalid | Ask the user for a valid `ak_...` key |
| 402 | Insufficient credits | Tell the user to top up, then retry |
| 403 | Account level too low for this model/api, or key lacks permission | Suggest a lower-tier model from the catalog, or ask the user to upgrade |
| 404 (poll) | Task id unknown/expired | Cannot resume — submit a new task |
| 406 | Unknown model id | Re-run `models` and use the exact id |
| 429 | Rate limited | Wait briefly and retry |
| 5xx | Server-side error | Safe to retry after a short wait |
| task timeout | Still running after `--timeout` (default 1800s) | The CLI prints a `poll --task-id ...` resume command — run it later; the task is NOT lost and won't be billed twice (billing settles at terminal state) |

## Important rules

- **Outputs expire.** The API is zero-storage: output URLs are short-lived upstream URLs. Only the local files downloaded by the CLI are durable — never hand users a raw output URL.
- **Billing.** Sync `gen` charges per successful call. `task` uses two-phase billing (hold on submit, settle at terminal state); **failed tasks are not charged**. Report the printed cost to the user.
- **Video takes minutes.** Keep `task` polling as-is; do not submit duplicates while one is running. If the user asks for several clips, submit them as separate sequential commands.
- **Prompt quality matters.** For image and video models, write rich, concrete prompts (subject, framing, lighting, motion, style, mood). When the user is vague, make tasteful cinematic choices rather than asking many questions.
