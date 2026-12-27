---
name: oxwai-media
description: Generate AI media — images, videos, TTS voiceovers, music, sound effects — through the Oxwai open API with a single API key. Use when the user asks to generate/create/edit an image, create/animate a video (text-to-video, image-to-video), synthesize speech or a soundtrack, or explicitly mentions Oxwai. Triggers on "生成图片", "画一张", "文生视频", "图生视频", "生成视频", "配音", "配乐", "音效", "generate an image", "make a video", "text to video", "image to video", "text to speech", "generate music", or any AI media generation request, even when no model is named. Also covers picking/recommending a model for a generation and estimating its credit cost ("用哪个模型", "推荐个模型", "更便宜的方案", "eco", "estimate cost"). Kling/可灵 anime-combat fight videos ("可灵", "kling", "kling 4.5", "动漫打斗", "动画打斗", "二次元打斗", "作画", "二创视频", "anime fight", "anime combat", "sakuga") route to the specialized flow in references/kling-anime-combat.md — prompt compile plus eco-first kling-4.5 model resolution. Chinese colossal-aesthetic still images ("中式巨物", "巨物美学", "白玉京", "天宫", "云上宫阙", "悬空宫城", "巨构", "奇观", "中式赛博", "colossal", "megalophobia", "megastructure", xianxia heavens, poetry-to-scene) route to references/chinese-colossal-image.md — wonder-pattern prompt compile on any image model the user picks from the catalog. Facial performance control in videos ("微表情", "表情控制", "面部表演", "眼神戏", "口型", "唇形同步", "强颜欢笑", "假笑", "塑料脸", "表情僵硬", "micro-expression", "facial expression", "lip sync", "stiff face") routes to references/micro-expression-video.md — muscle-directive + frame-timing expression blocks on any video model the user picks.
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

The skill ships three runners with the same core commands and output format. Node and Python also support `estimate` (cost estimates) and perform paid-call preflight with `--dry-run`; the POSIX sh + curl fallback is degraded. Detect what the machine has, use that one for the whole session:

1. Node.js >= 18 → `node scripts/oxwai.mjs ...` (identical command on every platform, including Windows)
2. Python >= 3.8 → `python3 scripts/oxwai.py ...` on macOS/Linux; on Windows `python3` usually does not exist → `python scripts/oxwai.py ...` (or `py scripts/oxwai.py ...` via the py launcher)
3. Neither, but POSIX sh + curl exist → `sh scripts/oxwai.sh ...` — degraded fallback: **no `-p` flag** (pass the full params object via `--params-json '<json>'`), **no `estimate` / `--dry-run` preflight**, grep-level JSON parsing, non-base64 data-URL outputs unsupported. On Windows this needs Git Bash or WSL; only use it when 1/2 are unavailable.

Detection: run `command -v node || command -v python3` — first hit wins; if neither exists, use the sh runner (verify `command -v curl`). On Windows the same probe works inside Git Bash but check `python` instead of `python3`; in PowerShell use `Get-Command node,python,py -ErrorAction SilentlyContinue` (cmd: `where.exe node` etc.).

All examples below use the node runner — substitute the runner you picked. Windows quoting note: in cmd/PowerShell, quote `-p` values with double quotes — bash-style single quotes are not quotes there; when agent tool calls run through Git Bash, the examples work as-is.

## Workflow

0. **Check saved defaults.** If `~/.oxwai-media/preferences.json` (Windows: `%USERPROFILE%\.oxwai-media\preferences.json`) exists and holds a confirmed default for this media family, verify the model id is still in the live catalog, then use it without asking — say so in one line — and skip step 1's selection discussion. If the saved id is gone from the catalog, say so and continue with step 1. File format and rules: [references/model-selection.md](references/model-selection.md).
1. **Choose the model — cost-aware.** Run `node scripts/oxwai.mjs models` for the quick list (it prints `type=`, `series=`, an `eco` marker, and the cost range). For an unfamiliar model id, run `node scripts/oxwai.mjs models --json` and read that model's entry: its `params` object IS the parameter contract, and it also carries modes, limits, and cost.
   - **User named a model:** resolve the exact id. If a `-eco` twin exists in the catalog, never pick silently — run **one** `estimate -m <id>,<id>-eco` call at the planned resolution/duration (a single request prices both) and show the two estimated costs side by side (always labeled 预估/estimate: eco pricing is dynamic), explain the trade-off in one line, and let the user choose.
   - **No model named — 询价 (quote) round; listing the options is the default.** Infer the family and required capabilities from the request and the catalog (`capability` flags, `modes`, `description` positioning, cost). Whenever **two or more models are viable, list them for the user and let them pick** — never appoint one as the pick and demote the rest to footnotes. Shortlist up to three candidates, price them **in one batched `estimate -m a,b,c` call** (the output array aligns with the -m order; a model that cannot be priced under the current params returns `{model, error}` without blocking the others — that error is exactly what submitting that model would hit), then present a numbered quote list — recommendation first, each entry model + 预估 cost (plus `max_cost` for eco) + one-line reason — and ask the user to choose. In the same round invite a spend ceiling: 「需要设积分上限吗？」 (yes + eco pick → `--max-credits <n>`; never invent a cap the user did not give). Skip the menu only on explicit delegation ("你定" / "随便" / "直接生成" / "挑最便宜最快的就好") or a single viable model (direct-confirm question below) — a small estimate or "快点" is **not** delegation. Full procedure: [references/model-selection.md](references/model-selection.md).
   - **Exactly one usable model → confirm, don't menu.** When capability filtering leaves a single candidate — including a user-named model with no `-eco` twin — never present an options menu. Price it with `estimate`, then ask **one direct question**: 「是否使用 `<model>` 生成？预估 ≈N 积分」(in the user's language; for eco models include the `max_cost` worst case) and proceed on confirmation. Fold it into the prompt-gate round (step 2) when that round is still open so the user answers everything at once. A menu of one is an interrogation, not a choice.
   - **Default params — stated in the ask round, overridable there.** Unless the request or the user says otherwise, plan: **image `aspect_ratio=9:16` + resolution 1K**, **video `aspect_ratio=16:9` + resolution 480p**. Map them onto the chosen entry's actual param names/enums from the catalog (`resolution="1K"` where that enum exists, otherwise the closest 9:16 `size`; video `resolution="480p"` or the entry's sub-1080p tier). Price the `estimate` at these defaults, list them in the same ask round as the model/cost question (「默认图 9:16 1K、视频 16:9 480p，要调比例或分辨率吗？」), and adopt whatever the user answers — ratio and resolution are chosen in that one round, never silently. Explicit user values, and a specialized flow's own param plan, always win over these defaults.
   - **Report the price before generating.** Whenever the estimate is ≳50 credits or the user shows any cost sensitivity, report the pre-hold figure (`estimated_cost` — for task-based models this is exactly what gets frozen on submit) and let the user confirm the model. For eco models also mention the worst case (`max_cost` across the fallback chain). Budget statements like "不要超过 100 积分" translate into `--max-credits 100` (see "Eco cost ceiling" below).
   - After the user makes an explicit choice among options, ask **once** whether to save it as the default for that family ("以后这类生成都默认用这个方案吗？"); if yes, write the preferences file. Never re-ask a family recorded as declined.
2. **Prompt gate.** Before building params, classify the user's prompt for the chosen model: concrete and executable → proceed; conceptual/vague → propose one concrete rewrite (user's language, the model's prompt style and char limits, plus the param defaults you intend to submit) and confirm in a single round — fold the model/cost question of step 1 into the same turn when it is still open. Never rewrite TTS wording silently; honor "直接生成" by skipping the gate. Rubric and rewrite patterns: [references/prompt-gate.md](references/prompt-gate.md).
3. **Choose sync vs async by the `taskBased` field.** In the catalog JSON every model entry carries `taskBased`: `true` → use `task` (returns a task id; the CLI polls to completion and downloads for you), `false` → use `gen` (returns results in one call). Do NOT guess by model type — the catalog mixes both (e.g. many image models are task-based).
4. **Build and validate params.** Pass each engine param with repeatable `-p key=value` (values auto-parse as JSON) or one `--params-json '<json>'`. Reference images / audio inputs must be **public URLs or base64 data URLs** — if the user provides a local file, read it, base64-encode it, and pass a data URL (keep it reasonable in size). Base64 encoders per platform: macOS/BSD `base64 <file> | tr -d '\n'`, GNU/Linux/Git Bash `base64 -w0 <file>`, Windows PowerShell `[Convert]::ToBase64String([IO.File]::ReadAllBytes('<file>'))`. The input-slot keys (e.g. `image_urls`) come from the model entry's `inputFiles` field in the catalog. With Node or Python, run the same `gen`/`task` command with `--dry-run` first; it reads the catalog and rejects unknown parameters, wrong enums/ranges, or the wrong sync/async command **without a billable call**, and prints a params-aware cost estimate. Add `--max-prompt-chars <n>` only when a cap is declared in the catalog's `params.prompt.desc` or proven **in this session** (user-reported 400, service doc) — never from memory of a past incident, and never preemptively: keep the prompt at full detail unless a preflight or a real rejection actually enforces a cap.
5. **Generate, then deliver.** Remove `--dry-run` and call the CLI once. It downloads every output to the output dir (default `./oxwai-outputs/`, override with `-o`) and prints each local file path plus the credits cost. Show the user the local paths (and the cost); embed/preview the files when the environment supports it. For eco models, note the settled cost against the earlier estimate when they differ.

## Specialized flow: Kling 4.5 anime-combat (可灵动漫打斗)

When the request is an anime-style fight/combat video on Kling — triggers: 可灵/Kling/kling 4.5 combined with 动漫打斗/动画打斗/动画对决/二次元打斗/作画/anime fight/anime combat/sakuga, or any fan-made (二创) combat video, with or without the model named — do **not** improvise from the generic prompt patterns. Read [references/kling-anime-combat.md](references/kling-anime-combat.md) first and follow it end to end:

1. **Model resolution + quote stage (询价), eco first.** Fuzzy-match the live catalog for kling + 4.5 — ids are inconsistent (`kling-4.5-eco`, `kling-v4.5-preview`, …), never guess from memory. Default to the `-eco` twin (standing preference for this flow) and run one batched `estimate -m <eco>,<preview>` at the planned draft params (a second call at 1080p when quoting the final) — report the eco pick's `estimated_cost` + `max_cost` and mention the twin's fixed price in one line; this replaces step 1's option menu, and the confirmation round below follows the single-candidate rule (「是否使用 kling-4.5-eco …」). No 4.5 in the catalog → take the newest kling-series entry and say so. The two variants differ in reference capability (eco = 1-6 all-round reference images, bound as `@图1`~`@图6` in a Chinese prompt or `@Image1`~`@Image6` in an English one; preview = single first frame), which decides the reference strategy inside the prompt compile.
2. **Compile the prompt** with the reference's six-step procedure — spec & reference strategy, copyright de-sensitization (zero proper nouns), dry-climate scene anchors, four-act storyboard, the anime-combat direction layer (receiver three-states, sakuga terms, camera discipline), four-segment output with self-check.
3. **One confirmation round.** Fold everything into the prompt-gate round (step 2): compiled prompt + model + params + both estimates (480p draft ≈ and 1080p final ≈), ask once. "直接生成" / an explicit final-quality ask skips straight to submission.
4. **Submit via `task` with `--dry-run` first**, then for real. First paid run defaults to a 480p draft (the methodology's own test path); after the user validates the draft, rerun the same prompt at 1080p. On moderation refusals, follow the reference's three-step rejection triage instead of rewording blindly.

## Specialized flow: Chinese colossal image (中式巨物生图)

When the request is a Chinese colossal-aesthetic still image — triggers: 中式巨物 / 巨物美学 / 白玉京 / 天宫 / 仙宫 / 云上宫阙 / 悬空宫城 / 巨构 / 奇观 / 中式赛博 / colossal / megalophobia / megastructure, a xianxia-heaven brief, a poem to turn into a scene, or a reference image to translate into the Chinese colossal style — read [references/chinese-colossal-image.md](references/chinese-colossal-image.md) first and follow it end to end:

1. **Model selection is fully open — no default model.** Pull `models --type image` and let the user pick; when nothing is named, recommend per the standard procedure ([references/model-selection.md](references/model-selection.md)): capability fit + one batched quote, at most three options; a single survivor gets the direct confirm question, not a menu. The user's pick always wins. One adaptation gate: the methodology compiles long paragraph prompts (250-350 CJK chars), so read the chosen entry's `params.prompt.desc` cap and compress into it — a genuinely smaller **catalog** cap is a mismatch worth flagging (hard compression to a sparse sketch, or a roomier model — the user decides); with no declared cap, compile at full length and never compress from a remembered incident (see Important rules).
2. **Compile** with the reference's procedure — pick a wonder archetype, write the one-second impossible relation, fill the seven scene genes, attach the scale-evidence chain (monumental operators for far-field, ambience operators for near-field), pass the three purity gates, output three prompt groups (dense / balanced / sparse × complementary cameras). Specialized architectural terms stay in Chinese characters in both language versions (斗栱 / 庑殿 / 鸱吻 …).
3. **Quote stage + one confirmation round** (folds into the prompt gate): three groups + chosen model + per-image and ×3 quotes + aspect ratios; ask once whether to generate all three or a subset.
4. **Submit via `--dry-run` first** — `gen` for sync entries, `task` for task-based ones (trust the `taskBased` field, e.g. minimax-h3-image) — one call per image. On drift (miniature / cyber / European pastiche), diagnose via the reference's failure table and regenerate only the failed group.

## Specialized flow: micro-expression video (微表情视频)

When the request is facial performance control in an AI video — triggers: 微表情 / 表情控制 / 面部表演 / 眼神戏 / 口型 / 唇形同步 / 强颜欢笑 / 假笑 / 塑料脸 / 表情僵硬 / 蜡像感 / micro-expression / facial expression / lip sync / stiff face / fake smile / plastic face — or the user complains the output's face looks stiff, fake, or formulaic — read [references/micro-expression-video.md](references/micro-expression-video.md) first and follow it end to end:

1. **Model selection is fully open — no default model.** The compiled expression block is engine-agnostic and embeds into any video model's prompt. Pull `models --type video` and let the user pick; when nothing is named, recommend per the standard procedure (capability fit — reference-image support matters when a face/identity reference is given — one batched quote, at most three options; single survivor → the direct confirm question). The user's pick always wins.
2. **Compile** with the reference's nine-step procedure — three-layer emotion stacking (L1 底色 / L2 情境 / L3 社交面具 with stated contradictions), muscle-region directives (Chinese muscle names + 0-10 intensity + onset-end), the eye-gaze layer as the aliveness switch, ≥3 asymmetry/imperfection items, the breathing & aliveness layer, the speech stack with per-clause lip shapes when dialogue exists, and frame-level timing whose segments sum to the submitted duration and whose final segment keeps natural micro-motion.
3. **Quote stage + one confirmation round** (folds into the prompt gate): compiled block + chosen model + params + estimate; ask once. Defaults when the input is ultra-rough: no dialogue, 5 s, 16:9, 480p, chest-up close-up, camera locked static, realistic-scale imperfections — disclose filled defaults in one line and let the user swap any of them in that round.
4. **Submit via `task --dry-run` first**, then for real (face reference via the entry's inputFiles slot when given). The block's internal timeline must match the `duration` param. On a stiff/plastic result, audit against the reference's self-check (missing asymmetry, zeroed breathing, over-intense direct translation, frozen ending), fix the specific gap, and regenerate.

## Eco cost ceiling (`--max-credits`)

When the user picks an `-eco` model, they can cap the spend in credits. Channels priced above the cap are excluded from execution **and** fallback, and the server pre-hold stays within it — so the generation either runs inside the budget or fails at estimate/submit time instead of billing more than the user accepted.

1. **Pre-check the cap** with `estimate -m <eco-model> -p ... --max-credits <n>` — same params you plan to submit. If the response errors (or the chain comes back unusable), the cap is too low for those params: say so, suggest raising it or switching to the standard model.
2. **Submit with the cap**: `task -m <eco-model> -p ... --max-credits <n>` (task route only — sync `gen` never runs eco models).
3. When the user states a budget ("不要超过 100 积分"), translate it to `--max-credits 100` and say so in one line. Never invent a cap the user did not give.

## Commands

```bash
# List models (authenticated /api/v1/models?type=... when OXWAI_MEDIA_API_KEY is set,
# public catalog otherwise). Quick list marks type=, series=, eco, cost range;
# --type <video|image|tts|...> filters by model type (omit or "media" for all media
# models — handy when you only need the video or image shortlist); --json = full
# catalog incl. per-model params contract.
node scripts/oxwai.mjs models [--type <t>] [--json]

# Estimate the credits cost of the planned submission — server-side, same caliber
# the server pre-holds on submit (eco channel chain, task usage uplift, source-video
# duration probing). Free read: no billable call, nothing charged. Multiple models
# comma-separated in one call: the output array aligns with the -m order; a model that
# cannot be priced returns {model, error} without blocking the others. --max-credits
# pre-checks the eco ceiling. Without an API key: local approximation from catalog
# pricing (the output says so).
node scripts/oxwai.mjs estimate -m <model>[,<model>...] [-p key=value]... [--params-json '<json>'] [--max-credits <n>] [--json]

# Sync generation: images / TTS / music / sound / tools → prints saved file paths + cost
node scripts/oxwai.mjs gen -m <model> [-p key=value]... [--params-json '<json>'] [-o <dir>]

# Async generation: video / digital human → submits, polls, downloads automatically.
# --max-credits <n> = eco cost ceiling (channels above it excluded from execution and
# fallback; the pre-hold stays within the ceiling; non-eco models ignore it).
node scripts/oxwai.mjs task -m <model> [-p key=value]... [--params-json '<json>'] [-o <dir>] [--no-wait] [--interval 5] [--timeout 1800] [--max-credits <n>]

# Resume polling a submitted task (e.g. after a timeout) and download outputs
node scripts/oxwai.mjs poll --task-id <id> [-o <dir>]

# Preflight a paid image call without submitting it (full-detail prompt — do not pre-compress)
node scripts/oxwai.mjs gen -m seedream-5.0-flash -p prompt="a full-detail, concrete prompt" -p aspect_ratio="3:2" --dry-run

# Add an explicit cap only when a smaller limit is proven in this session (catalog cap,
# user-reported 400, or service doc) — never from memory of an old incident
node scripts/oxwai.mjs gen -m <model> -p prompt="..." --max-prompt-chars <n> --dry-run
```

Examples:

```bash
# Text-to-image (defaults: 9:16, 1K — map onto the entry's actual param names)
node scripts/oxwai.mjs gen -m <image-model-id> -p prompt="a neon-lit alley in the rain, cinematic" -p aspect_ratio="9:16" -p resolution="1K"

# Image-to-video (reference image as public URL)
node scripts/oxwai.mjs task -m <video-model-id> -p prompt="camera slowly pushes in" -p image=https://example.com/ref.jpg

# Generate speech
node scripts/oxwai.mjs gen -m <tts-model-id> -p text="今天天气不错" -p voice=female-warm

# Compare a model with its eco twin before spending — one batched call
# (eco prices are dynamic — estimates)
node scripts/oxwai.mjs estimate -m seedance-2.5,seedance-2.5-eco -p resolution=480p -p duration=5

# Price three candidates at once, then let the user pick
node scripts/oxwai.mjs estimate -m kling-4.5,kling-4.5-eco,seedance-2.5-eco -p resolution=480p -p duration=5

# Pre-check an eco budget cap at the planned params before submitting
node scripts/oxwai.mjs estimate -m kling-4.5-eco -p resolution=480p -p duration=5 --max-credits 100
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
- **Prompt quality matters.** For image and video models, write rich, concrete prompts (subject, framing, lighting, motion, style, mood). When the user is vague, run the prompt gate: propose one concrete rewrite and confirm in a single round instead of interrogating; if the user declines optimization or asks for speed, make tasteful cinematic choices yourself and say which you made.
- **Costs are estimates until settled.** Any credit figure you show before generation comes from `estimate` / `--dry-run` and must be presented as an estimate (预估). With the API key set, `estimate` calls the server estimate API and returns the **pre-hold caliber** — `estimated_cost` for a task-based model is exactly what gets frozen on submit (usage-priced models include the 20% safety uplift), eco models carry `max_cost` (worst case across the fallback chain) and the `--max-credits` pre-check. Eco-model pricing is dynamic; report the settled cost the CLI prints after generation, and flag the difference when it matters. Never do cost math by hand from the catalog JSON — use `estimate`. Without a key, estimates are local approximations and the output labels them so.
- **Prompt limits come from the live catalog, not memory.** The only standing cap is the model entry's `params.prompt.desc`. Incident-derived caps go stale once the service fixes them — a model that once rejected long prompts may accept them today — so never compress a prompt or pass `--max-prompt-chars` based on a remembered or secondhand limit: that silently destroys detail the user asked for. Write the full-detail prompt the request deserves; only when preflight (`--dry-run`) or a real 400 **in this session** proves a smaller cap, compress (never truncate), flag the loss to the user, and pass `--max-prompt-chars <n>`. Do not probe an unknown limit with billable calls.
