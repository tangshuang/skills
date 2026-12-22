---
name: oxwai-media
description: Generate AI media — images, videos, TTS voiceovers, music, sound effects — through the Oxwai open API with a single API key. Use when the user asks to generate/create/edit an image, create/animate a video (text-to-video, image-to-video), synthesize speech or a soundtrack, or explicitly mentions Oxwai. Triggers on "生成图片", "画一张", "文生视频", "图生视频", "生成视频", "配音", "配乐", "音效", "generate an image", "make a video", "text to video", "image to video", "text to speech", "generate music", or any AI media generation request, even when no model is named.
---

# Oxwai Media

One API key, all media generation: images (text-to-image, image-to-image), video (text-to-video, image-to-video, async task-based), TTS, music, and sound effects. Usage-based billing in credits. Nothing is stored server-side — outputs are downloaded to local files immediately.

## Prerequisites

- `OXWAI_MEDIA_API_KEY` env var — create one in the Oxwai console; it starts with `ak_`.
  If it is not set, ask the user for it and explain how to export it. Do NOT proceed without it.
  Persist it so the non-interactive shells spawned by agent tool calls can see it:
  - macOS/Linux: put the `export` line in `~/.zshenv`, not `~/.zshrc` — zsh reads `.zshenv` on every
    invocation, including non-interactive shells, while `.zshrc` is only read by interactive terminals
    (bash: use `~/.bashrc` / `~/.profile`).
  - Windows: persist with `setx OXWAI_MEDIA_API_KEY ak_xxx` — a user-level env var visible to NEW
    processes only, so restart the terminal/Claude Code afterwards. For the current session only:
    PowerShell `$env:OXWAI_MEDIA_API_KEY = 'ak_xxx'` / cmd `set OXWAI_MEDIA_API_KEY=ak_xxx`.
- `OXWAI_MEDIA_API_BASE` env var (optional) — service base URL; defaults to `https://www.oxwai.com`. If the user (or the integration docs) provides a different address, it must be set explicitly in the environment; persist it alongside the key (same file on macOS/Linux, `setx OXWAI_MEDIA_API_BASE ...` on Windows).

## Pick a runner (once, at the start)

The skill ships three runners with the same core commands and output format. Node and Python also perform paid-call preflight and support `--dry-run`; the POSIX sh + curl fallback is degraded. Detect what the machine has, use that one for the whole session:

1. Node.js >= 18 → `node scripts/oxwai.mjs ...` (identical command on every platform, including Windows)
2. Python >= 3.8 → `python3 scripts/oxwai.py ...` on macOS/Linux; on Windows `python3` usually does not exist → `python scripts/oxwai.py ...` (or `py scripts/oxwai.py ...` via the py launcher)
3. Neither, but POSIX sh + curl exist → `sh scripts/oxwai.sh ...` — degraded fallback: **no `-p` flag** (pass the full params object via `--params-json '<json>'`), grep-level JSON parsing, non-base64 data-URL outputs unsupported. On Windows this needs Git Bash or WSL; only use it when 1/2 are unavailable.

Detection: run `command -v node || command -v python3` — first hit wins; if neither exists, use the sh runner (verify `command -v curl`). On Windows the same probe works inside Git Bash but check `python` instead of `python3`; in PowerShell use `Get-Command node,python,py -ErrorAction SilentlyContinue` (cmd: `where.exe node` etc.).

All examples below use the node runner — substitute the runner you picked. Windows quoting note: in cmd/PowerShell, quote `-p` values with double quotes — bash-style single quotes are not quotes there; when agent tool calls run through Git Bash, the examples work as-is.

## Workflow

1. **Pick a model.** Run `node scripts/oxwai.mjs models` for a quick id list. For an unfamiliar model id, run `node scripts/oxwai.mjs models --json` and read that model's entry: its `params` object IS the parameter contract, and it also carries modes, limits, and cost. See [references/models.md](references/models.md) for the model families and selection guidance.
2. **Choose sync vs async by the `taskBased` field.** In the catalog JSON every model entry carries `taskBased`: `true` → use `task` (returns a task id; the CLI polls to completion and downloads for you), `false` → use `gen` (returns results in one call). Do NOT guess by model type — the catalog mixes both (e.g. many image models are task-based).
3. **Build and validate params.** Pass each engine param with repeatable `-p key=value` (values auto-parse as JSON) or one `--params-json '<json>'`. Reference images / audio inputs must be **public URLs or base64 data URLs** — if the user provides a local file, read it, base64-encode it, and pass a data URL (keep it reasonable in size). Base64 encoders per platform: macOS/BSD `base64 <file> | tr -d '\n'`, GNU/Linux/Git Bash `base64 -w0 <file>`, Windows PowerShell `[Convert]::ToBase64String([IO.File]::ReadAllBytes('<file>'))`. The input-slot keys (e.g. `image_urls`) come from the model entry's `inputFiles` field in the catalog. With Node or Python, run the same `gen`/`task` command with `--dry-run` first; it reads the catalog and rejects unknown parameters, wrong enums/ranges, or the wrong sync/async command **without a billable call**. When service guidance or a verified incident provides a prompt cap missing from the catalog, add `--max-prompt-chars <n>`.
4. **Generate, then deliver.** Remove `--dry-run` and call the CLI once. It downloads every output to the output dir (default `./oxwai-outputs/`, override with `-o`) and prints each local file path plus the credits cost. Show the user the local paths (and the cost); embed/preview the files when the environment supports it.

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

# Preflight a paid image call without submitting it
node scripts/oxwai.mjs gen -m seedream-5.0-flash -p prompt="compact but concrete prompt" -p aspect_ratio="3:2" --dry-run

# Add an explicit cap only when the catalog omits a verified service limit
node scripts/oxwai.mjs gen -m seedream-5.0-flash -p prompt="compact but concrete prompt" -p aspect_ratio="3:2" --max-prompt-chars 45 --dry-run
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
| 400 | Application/parameter rejection | Do **not** use the same paid request to debug. Run `--dry-run`, shorten the prompt, and remove params not in the catalog. Cloudflare headers only prove the proxy is present; they do not prove Cloudflare created the 400. |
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
- **Billing.** Sync `gen` charges per successful call. `task` uses two-phase billing (hold on submit, settle at terminal state); **failed tasks are not charged**. Report the printed cost to the user. If a generation succeeds but download fails, the CLI prints the cost and saves the signed source in a `.failed-source.txt` file for an immediate retry — do not submit a duplicate solely because the first download failed.
- **Debug without spending.** Never probe a billable endpoint with raw `curl`/`fetch`. Use `--dry-run`, then make one intentional generation call. Reconcile store billing by successful request IDs, not by counting every rejected 400.
- **Video takes minutes.** Keep `task` polling as-is; do not submit duplicates while one is running. If the user asks for several clips, submit them as separate sequential commands.
- **Prompt quality matters.** For image and video models, write rich, concrete prompts (subject, framing, lighting, motion, style, mood). When the user is vague, make tasteful cinematic choices rather than asking many questions.
- **Prompt limits can lag the catalog.** A catalog description may advertise more space than the service enforces. For example, Seedream 5.0 Flash advertised 300 CJK chars, but longer prompts returned an opaque 400 after a 45-char CJK prompt succeeded. Until its catalog exposes the real maximum, pass `--max-prompt-chars 45` for that model and compress the prompt if preflight rejects it. Do not probe an unknown limit with billable calls.
