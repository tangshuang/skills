---
name: oxwai-media
description: Generate AI media through the Oxwai open API with a single API key — images (text- and image-to-image), videos (text- and image-to-video), TTS voiceovers, music, and sound effects, plus media post-processing tools (remove background, erase unwanted parts, upscale, invisible watermark), billed in credits. Use whenever the user asks to generate or edit an image, create or animate a video, synthesize speech or a soundtrack, or process an existing image / video / audio — remove background, erase objects, upscale — even when no model is named, and also to pick a model or quote the credit cost. Triggers include 生成图片, 画一张, 文生视频, 图生视频, 配音, 配乐, 去背景, 抠图, 智能擦除, 去水印, 高清放大, 图片放大, 用哪个模型, 上传文件, 临时链接, generate an image, make a video, text to video, text to speech, remove background, erase objects, upscale image, estimate cost, upload a file, get a temporary URL. Specialized flows with their own reference — Kling anime-combat video (可灵打斗, kling, 动漫打斗, 二次元打斗, 作画, anime fight, sakuga), Chinese colossal-aesthetic image (中式巨物, 巨物美学, 天宫, 奇观, 巨构, colossal, megalophobia), cinematic portrait image — mandatory for **any image brief whose subject is a single person, where the person themselves is the deliverable** (生成人物, 人物形象, 角色, 少女, 女孩, 男孩, 女人, 男人, 穿…的女孩, a woman, a man, a girl, a character; 人像, 写真, 电影感人像, 胶片感, 人像摄影, 女性人像, 新中式, 江南人像, 洛丽塔, 锁脸, portrait, cinematic portrait, film portrait, female portrait; NOT panoramic briefs where the person is a small scene element), and facial micro-expression video (微表情, 口型, 唇形同步, 假笑, micro-expression, facial expression, lip sync, stiff face).
---

# Oxwai Media

One API key, all media generation: images (text-to-image, image-to-image), video (text-to-video, image-to-video, async task-based), TTS, music, and sound effects — plus post-processing tools (remove background, erase, upscale, invisible watermark) in the same catalog. Usage-based billing in credits. Nothing is stored server-side — outputs are downloaded to local files immediately.

## Language — hard constraint

**Reply in the user's language.** The language the user opens the conversation in is the language of everything the agent says to them — replies, questions, option lists, confirmations, error explanations. A user who writes English must never be handed a Chinese menu, and a user who writes Chinese must never be handed an English one; if the user switches language, follow them. A question the user cannot read is not a question.

Everything in this skill is written in English as the canonical wording — templates, the ask-round blocks, suggested prompts. **Render it into the user's language before sending; never paste the English wording at a non-English user.** Three things keep their exact form: identifiers (model ids, param values, CLI commands), the trigger keywords used for routing, and the specialized terms a flow pins to Chinese characters (斗栱 / 颧大肌).

## Prerequisites

- `OXWAI_MEDIA_API_KEY` env var — create one in the Oxwai console; it starts with `ak_`. If it is not set, ask the user for it and explain how to export it. Do NOT proceed without it. Persist it so the non-interactive shells spawned by agent tool calls can see it:
  - macOS/Linux: put the `export` line in `~/.zshenv`, not `~/.zshrc` — zsh reads `.zshenv` on every invocation, including non-interactive shells, while `.zshrc` is only read by interactive terminals (bash: use `~/.bashrc` / `~/.profile`).
  - Windows: persist with `setx OXWAI_MEDIA_API_KEY ak_xxx` — a user-level env var visible to NEW processes only, so restart the terminal/Claude Code afterwards. For the current session only: PowerShell `$env:OXWAI_MEDIA_API_KEY = 'ak_xxx'` / cmd `set OXWAI_MEDIA_API_KEY=ak_xxx`.
- `OXWAI_MEDIA_API_BASE` env var (optional) — service base URL; defaults to `https://www.oxwai.com`. If the user (or the integration docs) provides a different address, it must be set explicitly in the environment; persist it alongside the key (same file on macOS/Linux, `setx OXWAI_MEDIA_API_BASE ...` on Windows).

## Pick a runner (once, at the start)

The skill ships three runners with the same core commands and output format. Node and Python also support `estimate` (cost quotes) and paid-call preflight with `--dry-run`; the POSIX sh + curl fallback is degraded. Detect what the machine has, use that one for the whole session:

1. Node.js >= 18 → `node scripts/oxwai.mjs ...` (identical command on every platform, including Windows)
2. Python >= 3.8 → `python3 scripts/oxwai.py ...` on macOS/Linux; on Windows `python3` usually does not exist → `python scripts/oxwai.py ...` (or `py scripts/oxwai.py ...` via the py launcher)
3. Neither, but POSIX sh + curl exist → `sh scripts/oxwai.sh ...` — degraded: **no `-p` flag** (pass the full params object via `--params-json '<json>'`), **no `estimate` / `--dry-run` preflight**, grep-level JSON parsing, non-base64 data-URL outputs unsupported. `apply` works here (curl sends the multipart form; the file path goes via `-f <file>` instead of a positional). On Windows this needs Git Bash or WSL.

Detection: run `command -v node || command -v python3` — first hit wins; if neither exists, use the sh runner (verify `command -v curl`). On Windows the same probe works inside Git Bash but check `python` instead of `python3`; in PowerShell use `Get-Command node,python,py -ErrorAction SilentlyContinue` (cmd: `where.exe node` etc.).

All examples below use the node runner — substitute the runner you picked. Windows quoting note: in cmd/PowerShell, quote `-p` values with double quotes — bash-style single quotes are not quotes there; when agent tool calls run through Git Bash, the examples work as-is.

## Interaction protocol — quote first; images and audio generate immediately, video on command

Three phases shape every request: **collect silently** → **list and quote** → **execute**. Which deliverable a turn ends on follows the media family's consent default (The generation gate): **an image or audio generation brief executes immediately by default** — the ★ cheapest-capable plan, stated with its estimate in one line, then generated in the same turn; **a video / digital-human brief** (or any family switched to confirming) ends at the listing and waits for the go-ahead; **a question about models or cost** always ends at the listing, whatever the family. Only execution spends credits, and it never runs on the agent's own inference alone — consent always exists, as a family default or an explicit go-ahead.

### Phase 1 — Collect (no questions)

Never ask the user for something the request, the saved preferences, the catalog, or the defaults table already answers.

1. **Key.** `OXWAI_MEDIA_API_KEY` missing → ask for it now; the only question allowed before the ask round.
2. **Saved default.** `~/.oxwai-media/preferences.json` (Windows `%USERPROFILE%\.oxwai-media\`) holds a confirmed plan for this media family → verify the id is still in the catalog, reuse it, say so in one line, and drop the model menu. Id gone → say so and select afresh.
3. **Catalog.** `models --type <family>` gives the quick list — comma-separated types combine (`image,image_tool` = image models + image-processing tools, likewise `video,video_tool`, `audio_tool`; a 去背景 request resolves `remove-background` and an erase request `erase-image` from the same `?type=image_tool&client=agent` query — recipe in [references/models.md](references/models.md)). For each shortlisted model read its contract — `params` (the parameter contract), `capability`, `modes`, `inputFiles`, `limits`, `taskBased` — from `models --json`: the CLI requests the **agent projection** (`client=agent`: pricing tables and UI copy stripped, desc monolingual — ≈10× smaller), so a family dump (video ≈ tens of KB) is readable whole; a full-catalog dump still warrants write-to-file + extract. Pricing is NOT in the projection — quote via `estimate`, never from the catalog. Field reference: [references/models.md](references/models.md).
4. **Slots.** Take every value the request states (model, style, ratio, resolution, duration, count, reference files, budget …) and fill the rest from the table:

   | Slot | Image | Video | Audio (TTS / music / sound) |
   |---|---|---|---|
   | Style | photorealistic photography | photorealistic photography | — |
   | Aspect ratio | `9:16` | `16:9` | — |
   | Resolution | `1K` | `480p` | the model default (`sample_rate` / `bitrate` where present) |
   | Duration | — | the model's `duration` default | the model default; TTS follows its text |
   | Count | **1** | **1** | **1** |
   | Budget ceiling | none | none | none — only when the user gives one |

   Map the values onto each model's real param names and enums (`resolution="1K"` or `"1k"`, the closest `size`, …). Where a model offers no 480p tier, plan its lowest tier instead and flag it. **Pass the values explicitly in `estimate` and in the submission** — an omitted param falls back to the model's own catalog default, which differs (`aspect_ratio=16:9`, `720p`). Explicit user values and a specialized flow's own param plan always win.

   **K-words in the brief — 8K / 4K / 超高清 / ultra HD — are quality intent by default, not output size.** Users almost always mean "photographic quality as clear as 8K", not an 8K deliverable — and a quality tag adds nothing to the prompt (quality lives in the medium lock, the concrete texture / grain / skin wording; the flow docs ban 8K / masterpiece piles). Default reading: **quality** — strip the K-tag from the prompt, keep the resolution at the family default (the tier the user otherwise named), and disclose the reading in the plan line. **A firm size reading — the K-tier attached to 分辨率 / 尺寸 / resolution / size / pixels, or stated as the deliverable's spec — is a blocking question, never a silent plan** (The generation gate): quote the tier against the family default and wait for the yes; many entries offer no 8K tier at all, so the question often becomes "closest 4K (≈N) or default 1K (≈M)?". This rule sits in front of "explicit user values win" — a stated K-tier enters the plan only after the reading is confirmed.

   **Style is photorealistic photography by default — lock it into the first clause.** Open every image and video prompt with the medium lock: "Photorealistic photograph, shot on a full-frame camera, 35 mm lens, natural light" / 「写实摄影，实拍」 for images, "Photorealistic live-action footage, real camera" / 「写实摄影，实拍视频」 for video. Then write real materials and skin texture, a real light source, true-to-life color, photographic depth of field. Never use illustration, anime, 3D-render, painting, matte-painting, or concept-art wording — not in the opening, not anywhere. The only exceptions: (a) the user explicitly names another art style for this request, or (b) a specialized flow pins its own style — the Kling anime-combat flow is always animation. A flow's own "render register" text obeys the same default.

   **Count is 1 — always.** An image, a video, and an audio clip are each generated **one at a time**: never a batch, a grid, or a series in one call, and never several calls in a row, unless the user explicitly asks for more — a specific number, or a list of distinct items ("one per character"). A vague plural ("some", "a few", 几张) is not a request for more: plan 1 and ask for the exact number in ⑤ when a round happens; under image / audio auto-consent plan 1, disclose it in the plan line, and let the user ask for more explicitly. Leave every multi-output param at a single output (`n=1`; never switch on `sequential_image_generation` / `max_images`).
5. **Shortlist — cheapest-capable-first.** Capability filter first (a candidate must fully accomplish the request: `capability`, `modes`, `inputFiles`, `limits`), then price-rank the survivors into a three-tier menu: **① the cheapest model that fully accomplishes the request (★, the default recommendation — usually an eco variant) ② the second-cheapest ③ the highest-quality option (usually an official non-eco channel)**. Rank by the quoted `estimated_cost`, never the catalog range; tie-breaks and heuristics: [references/model-selection.md](references/model-selection.md). A model the user names overrides the ranking.
6. **Quote.** One batched `estimate -m a,b,c` at the planned params — free, server-side, pre-hold caliber. Eco prices are dynamic, so every figure is an estimate.
7. **Prompt — one, in a code block.** Deliver a single prompt, composed to fit the planned ratio (the default when the user gives none), in a fenced code block the user can copy verbatim; variants only on explicit request. Concrete and executable → use as written. Conceptual → draft one concrete rewrite (rubric and per-family patterns: [references/prompt-gate.md](references/prompt-gate.md)). A specialized flow compiles per its reference. Never rewrite TTS wording silently. **In-frame text is user-authored**: legible words appear only with the user's exact wording (quoted, one occurrence, position + orientation); a 细节英文点缀-style tag with no words given is template filler — render no text, disclose the reading, invite the exact words ([references/prompt-gate.md](references/prompt-gate.md)).

### Phase 2 — List and quote (video briefs; consent-off families; model / cost questions)

The listing is the turn's deliverable for a **video or digital-human brief** (consent off by default), for **any family switched to confirming**, and for **any question about models or cost**. For an **image / audio brief with the family consent on** (the default) skip this phase: deliver the prompt in a code block, state the ★ plan and its estimate in one line, and go straight to Phase 3. Send the ask round — one message, **in the user's language** (Language — hard constraint) — and drop the parts a case does not need:

```text
① Models & quotes (all estimates)            ★ = recommended — cheapest that meets the goal
   1. <model>   ≈N credits                   <one-line reason>
   2. <model>   ≈N credits, worst case ≈M    <reason>        ← eco lines carry the worst case
② Params: photorealistic · 9:16 · 1K · 1 image   ← the slots; want a different style, ratio or resolution?
③ Prompt: <the full text in a code block; a compact preview only when very long>
④ Credit ceiling: set one? blank = no limit  ← an eco pick can be capped with --max-credits
⑤ Still needed from you: <at most 3 decisive questions, each with its default>
Reply with your picks — e.g. "1, switch to 16:9, cap 100". Nothing is generated until you start it (see the gate below).
```

- **Model menu — cheapest-capable-first.** When a listing happens, list the Phase-1 trio and let the user pick: **1 = cheapest viable (★, the default recommendation)** · **2 = second-cheapest** · **3 = highest quality (usually an official non-eco channel)**. The ★ sets the default, it never hides the alternatives — every option is listed on the same footing. Exactly one viable model — including a user-named model with no `-eco` twin → no menu: show ②–⑤ with that single plan and its estimate. A named model **with** an `-eco` twin → the two of them are the menu, the named one leading (a named model is itself a pick). Only a specialized flow may replace the menu with its own pick (the Kling flow's eco-first rule).
- **Settle everything now.** The reply should fix model · style · ratio · resolution · duration · count · budget ceiling · prompt changes · the flow's open creative questions. Ask only what cannot be defaulted and changes the result; anything else takes a default and is disclosed in ②. Whatever is left for later costs another round.
- **Hand-off.** 「你定」/「随便」/"you decide" / "whatever" — 直接生成 included — decides *what* to generate: instead of listing a menu the agent goes with the **★ cheapest-capable plan**, stated with its estimate in one line. It never decides *whether*: for video — and any family switched to confirming — the generation gate below still applies.
- **Ceiling.** Only from the user. A stated budget becomes `--max-credits <n>`.
- **After the reply.** Apply the picks. A reply is never itself permission to generate: it either settles the plan (pass the gate) or changes it (re-quote, then pass the gate).
- **Save as default.** Only when the user asks ("save as default") — never a blocking question.

### The generation gate — family-defaulted consent, never the agent's own inference

A paid call — `gen` or `task` without `--dry-run` — spends credits the moment it runs, and nothing un-spends them. So a paid call runs only on **consent for the exact plan on the table: model · params · count · estimate, all already shown to the user**. The free commands — `models`, `estimate`, `--dry-run` — are never gated. Consent resolves in this order:

1. **Explicit preference, else the family default.** `~/.oxwai-media/preferences.json` ([references/model-selection.md](references/model-selection.md)) can switch any family's gate in either direction — `defaults.<family>.autoGenerate`, else the top-level `autoGenerate`, else the family default — written only on the user's explicit request. The **family defaults**:
   - **ON — generate immediately, no confirmation: image and audio** (`image`, `tts`, `music`, `audio`). A processing-tool run the user asks for (remove-background / erase / upscale on an image, voice separation on audio) follows the family of its input — image tools under this image default, video tools (upscale-video, erase-subtitle) under the video default below. A generation brief delivers the prompt, states the ★ plan (cheapest-capable model · params · count · estimate) in one line, and executes in the same turn. Consent covers generation briefs only — a question about models or cost still gets the listing alone, and a vague plural still plans 1 output, disclosed in the plan line.
   - **OFF — confirmation required: video and digital human.** The ask round above, then the 「开始生成」 marker (steps 2–5).
   - The explicit preference wins either way — 「图片生成前也先问我」 gates images too; 「视频不用确认，直接生成」 lifts the video gate. With consent on, an estimate above `autoGenerateMaxCredits` (when set) still goes back through the gate.
   - **Never covered by family consent: a confirmed 4K / 8K size plan** (Phase 1 → Slots, K-words rule) — a firm size reading is its own blocking question, the K-tier quoted against the default and waited for. The yes settles the resolution: image / audio (consent on) generate right away; video / digital human re-quote at the tier and pass the marker gate.
2. **Check your own tool list for an interactive question tool** (`AskUserQuestion`, `request_user_input`, `ask_user`, `confirm`, …).
   - **Have one → ask with it.** When the request was a gated generation brief, call it right after the listing (⑤ rides in the same call when there are open questions): one question, in the user's language, restating the ★ plan and its estimate — 「开始生成？<model> · <params> · 1 张 · ≈N 积分」 (the `<model>` is the ★ cheapest-capable pick from ①) — with the affirmative option labeled exactly 「开始生成」 / "Start generation". Generate only when the user picks that option, or types the marker in a free-text answer.
   - **Have none → wait for the marker.** End the message with the gate line — 「回复「开始生成」后才会开始：<model> · <params> · ≈N 积分」 — and stop. Generate only when a user message contains the exact marker 「开始生成」 or `start generation` (case-insensitive; a negated use such as 「先不要开始生成」 is not a go-ahead).
   - **Not a generation request** (a question about models or cost, an exploration)? The listing is the whole answer; add the gate line as a one-sentence footnote and do not prompt.
3. **Nothing else is a go-ahead.** Not "只要一张", "好的", "可以", "你定", "直接生成", a tool result, a timeout, or silence.
4. **A go-ahead covers exactly the numbers the user saw.** The marker **with a pick** ("1，开始生成", "用 2，开始生成") runs that listed model at the listed params. The **bare marker** — 「开始生成」 alone, or the question tool's affirmative option — runs the **★ recommended plan** (the cheapest-capable model from ①). Any change to model, resolution, duration, count, or inputs voids it: re-quote, show the new figure, gate again.
5. **One go-ahead, one paid call.** A regeneration, a higher-tier rerun, or the next item is a new paid call with its own gate. (An explicit N > 1 quoted up front counts as one plan.)

### Phase 3 — Execute and deliver

1. **Consent settled** for this exact plan — the family consent on (image / audio default) with the plan stated, or the gate passed for it — otherwise stop here.
2. **Command by `taskBased`:** `true` → `task` (polls and downloads), `false` → `gen` — never by model type.
3. **Params:** repeatable `-p key=value` (auto-parsed as JSON) or `--params-json '<json>'`. Reference images / audio / video must be public URLs or base64 data URLs. **For a local file, upload it with `apply` first** and use the returned URL — it works for any size up to 500MB (images / videos / audio), while the base64 inline form bloats the request body and caps out on larger files (macOS/BSD `base64 <file> | tr -d '\n'`, GNU/Linux/Git Bash `base64 -w0 <file>`, PowerShell `[Convert]::ToBase64String([IO.File]::ReadAllBytes('<file>'))` — keep it for small images only). Input-slot keys come from the entry's `inputFiles`.
4. **Preflight:** the same command with `--dry-run` — validates against the catalog with no billable call and prints the cost. A fix that changes model, resolution, duration, count, or inputs sends you back through the gate.
5. **Generate once.** The CLI downloads every output to `~/.oxwai-media/outputs/` (the per-user dir that also holds `preferences.json`, created if missing; override with `-o`) and prints local paths, the `request_id`, and credits. Show the user the paths, the `request_id`, and the cost. The `request_id` is the consumption record id — the same string shown under the item name on the billing/consumption page; the `task_id` (async tasks) is only the polling handle. For eco models, flag settled-vs-estimate when they differ.

## Specialized flows

When a request matches, read the reference **first** and follow it end to end — do not improvise from the generic prompt patterns. Each flow keeps the interaction protocol above; its reference holds the full procedure.

| Flow | Triggers | What the reference adds |
|---|---|---|
| Kling anime-combat → [references/kling-anime-combat.md](references/kling-anime-combat.md) | 可灵 / Kling / kling 4.5 with 动漫打斗 / 动画打斗 / 动画对决 / 二次元打斗 / 作画 / anime fight / anime combat / sakuga; any fan-made (二创) combat video | Kling 4.5 resolved live, eco twin first; fixed animation style; moderation-safe six-step prompt compile; 480p draft, then 1080p final — each run gated |
| Chinese colossal image → [references/chinese-colossal-image.md](references/chinese-colossal-image.md) | 中式巨物 / 巨物美学 / 白玉京 / 天宫 / 仙宫 / 云上宫阙 / 悬空宫城 / 巨构 / 奇观 / 中式赛博 / colossal / megalophobia / megastructure; a xianxia-heaven / cloud-palace / mythic-beast-borne-city brief, a poem to turn into a scene, a reference image to restyle — or to refine a prompt for one | Model fully open (the user picks); wonder-pattern prompt compile, photorealistic by default; one prompt in a code block (density / camera variants only on request), one image generated |
| Micro-expression video → [references/micro-expression-video.md](references/micro-expression-video.md) | 微表情 / 表情控制 / 面部表演 / 眼神戏 / 口型 / 唇形同步 / 强颜欢笑 / 假笑 / 塑料脸 / 表情僵硬 / 蜡像感 / micro-expression / facial expression / lip sync / stiff face / fake smile / plastic face; or the user says a face looks stiff or fake | Model fully open (the user picks); muscle-directive + frame-timing expression block; defaults 5 s, photorealistic, no dialogue, static chest-up close-up |
| Cinematic portrait image → [references/cinematic-portrait-image.md](references/cinematic-portrait-image.md) | **Any image brief whose subject is a single person, where the person themselves is the deliverable** — 生成人物 / 人物形象 / 角色 / 少女 / 女孩 / 男孩 / 女人 / 男人 / 穿…的女孩, a woman / a man / a girl / a character — even with none of the portrait keywords; 人像 / 写真 / 电影感人像 / 胶片感 / 人像摄影 / 女性人像 / 新中式人像 / 江南人像 / 洛丽塔 / 锁脸 / 同人连拍 / portrait / cinematic portrait / film portrait / female portrait / face lock; or the user says a portrait still looks stiff, fake, or AI-plastic. NOT for panoramic / landscape briefs where the person is a small scene element (generic path, or the colossal flow for 中式巨物 scenes) | Model fully open (the user picks); seven-segment cinematic-portrait compile plus the mandatory realism pass (subject anchor × caught-mid-action × gaze & micro-expression × beauty look & fabric × story props × micro-scene & directional light × lens & film); face-lock mode for reference photos; Jiangnan 新中式 and European tea-party registers; serial prop-rotation shoots; defaults 9:16 · 1K, one image per request |

## Eco cost ceiling (`--max-credits`)

For an `-eco` model, `--max-credits <n>` excludes the channels priced above the cap from execution **and** fallback — the run stays inside the budget or fails at estimate/submit time (per-second billing settles on the actual output and may slightly exceed it).

1. **Pre-check** with `estimate -m <eco-model> -p ... --max-credits <n>` — the same params you plan to submit. An error (or an unusable chain) means the cap is too low: say so, suggest raising it or switching to the standard model.
2. **Submit with the cap**: `task -m <eco-model> -p ... --max-credits <n>` (task route only — sync `gen` never runs eco models).

## Commands

```bash
# List models. Default: one line per model — type=, eco marker, cost range.
# --type <video|image|tts|...> filters by family, comma-separated to combine (image,image_tool =
# image models + image-processing tools; image_tool / video_tool / audio_tool select tool entries);
# --json = the agent projection (client=agent: pricing tables / UI copy stripped, desc monolingual)
# — the params contract without the bulk. Pricing is not in the projection: quote with `estimate`.
node scripts/oxwai.mjs models [--type <t>[,<t>...]] [--json]

# Upload a local file (image / video / audio, ≤ 500MB) → short-lived public URL (fixed
# 15 minutes, server-enforced — not adjustable) for reference-material params in gen/task.
# Free, idempotent (same content → same URL). Upload right before submitting; if the URL
# lapses, re-apply.
node scripts/oxwai.mjs apply <file> [--json]

# Quote the planned submission — free, server-side, pre-hold caliber; several models in one call
# (an unpriceable one returns {model, error} without blocking the rest); --max-credits pre-checks the eco ceiling
node scripts/oxwai.mjs estimate -m <model>[,<model>...] [-p key=value]... [--params-json '<json>'] [--max-credits <n>] [--json]

# Sync generation: images / TTS / music / sound / tools → prints saved file paths + cost
node scripts/oxwai.mjs gen -m <model> [-p key=value]... [--params-json '<json>'] [-o <dir>] [--dry-run]

# Async generation: video / digital human → submits, polls, downloads automatically
node scripts/oxwai.mjs task -m <model> [-p key=value]... [--params-json '<json>'] [-o <dir>] [--no-wait] [--interval 5] [--timeout 1800] [--max-credits <n>] [--dry-run]

# Resume polling a submitted task (e.g. after a timeout) and download outputs
node scripts/oxwai.mjs poll --task-id <id> [-o <dir>]
```

Examples (`-m` values are placeholders — take real ids from the live `models` list each time; no id quoted in this skill is a default pick):

```bash
# Text-to-image with the defaults
node scripts/oxwai.mjs gen -m <image-model-id> -p prompt="a neon-lit alley in the rain, cinematic" -p aspect_ratio="9:16" -p resolution="1K"

# Local file → temporary URL (use the printed url: value as the reference param in gen/task)
node scripts/oxwai.mjs apply ./ref.jpg

# Image-to-video with the defaults (reference image as a public URL — e.g. the apply result)
node scripts/oxwai.mjs task -m <video-model-id> -p prompt="camera slowly pushes in" -p image=https://example.com/ref.jpg -p aspect_ratio="16:9" -p resolution=480p

# Generate speech
node scripts/oxwai.mjs gen -m <tts-model-id> -p text="今天天气不错" -p voice=female-warm

# One batched quote for the shortlist — ids chosen from the live list for this request
node scripts/oxwai.mjs estimate -m <a>,<b>,<c> -p aspect_ratio="16:9" -p resolution=480p -p duration=5

# Pre-check an eco budget cap at the planned params
node scripts/oxwai.mjs estimate -m <eco-model> -p resolution=480p -p duration=5 --max-credits 100
```

## Error handling

The CLI exits non-zero and prints `[HTTP <status>] <code>: <message>` plus a hint. Act on it:

| Signal | Meaning | What to do |
|---|---|---|
| 400 | Application/parameter rejection | Do **not** use the same paid request to debug. Run `--dry-run`, drop params not in the catalog, and only if a long prompt still 400s compress it (see Important rules) |
| 401 / missing key | `OXWAI_MEDIA_API_KEY` absent or invalid | Ask the user for a valid `ak_...` key |
| 402 | Insufficient credits | Tell the user to top up, then retry |
| 403 | Account level too low for this model/api, or key lacks permission | Suggest a lower-tier model from the catalog, or ask the user to upgrade |
| 404 (poll) | Task id unknown/expired | Cannot resume — submit a new task |
| 406 | Unknown model id | Re-run `models` and use the exact id |
| 429 | Rate limited | Wait briefly and retry |
| 5xx | Server-side error | Safe to retry after a short wait |
| task timeout | Still running after `--timeout` (default 1800s) | The CLI prints a `poll --task-id ...` resume command — run it later; the task is NOT lost and won't be billed twice (billing settles at terminal state) |

Polling (`task` after submit, and `poll`) is read-only and idempotent, so the CLI itself tolerates transient poll failures: network errors and 400/408/429/5xx responses are retried up to 4 times with backoff (`poll failed 1/4 ... retrying` lines). A 400 on the poll endpoint is the server's unmapped-error fallback, not a request rejection — do not abandon the task or resubmit while those retries are running. 404 (task gone) and auth errors stay fatal.

## Important rules

- **Outputs expire.** The API is zero-storage: output URLs are short-lived upstream URLs. Only the local files downloaded by the CLI are durable — never hand users a raw output URL.
- **Reference URLs from `apply` expire too** — **fixed 15 minutes, server-enforced, not adjustable** (temporary-transit semantics; the service is not a file host). Upload right before submitting the generation; the same content re-applies idempotently (same URL). If a long-queued task ever rejects an expired input, re-apply and resubmit. A user's own public URL or a small base64 data URL stays valid regardless — but prefer `apply` for local files: it handles videos and any size up to 500MB where the inline form caps out.
- **Save downloaded references with their extension.** The upstream image itself almost always carries a type (URL extension or response `Content-Type`) — a file saved as `download` / `image` / `blob` lost it at save time. The server requires a media extension in the uploaded file name. URL with an extension → save it as `ref.<ext>` (`curl -sL -o ref.png '<url>'`); URL without one → fetch, read the response content type, and rename accordingly: `ct=$(curl -sL -o ref '<url>' -w '%{content_type}')` then `image/png`→`.png`, `image/jpeg`→`.jpg`, `image/webp`→`.webp`, `image/gif`→`.gif`, `video/mp4`→`.mp4`, `audio/mpeg`→`.mp3`, `audio/wav`→`.wav` (`mv ref ref.png`; PowerShell: `Invoke-WebRequest '<url>' -OutFile ref.png` after checking `$resp.Headers['Content-Type']`).
- **Billing.** Sync `gen` charges per successful call. `task` uses two-phase billing (hold on submit, settle at terminal state); **failed tasks are not charged**. Report the printed cost to the user, and keep the printed `request_id` with the result — it is the consumption record id shown on the billing/consumption page (the `task_id` shown at submit time is only for `poll --task-id` resume). If a generation succeeds but download fails, the CLI prints the cost and saves the signed source in a `.failed-source.txt` file for an immediate retry — do not submit a duplicate solely because the first download failed.
- **Debug without spending.** Never probe a billable endpoint with raw `curl`/`fetch`. Use `--dry-run`, then make one intentional generation call.
- **Consent before every paid call.** Listing and quoting are free. A billable `gen`/`task` call runs under the family's consent default — image / audio on (generate immediately, plan stated), video / digital human off (wait for 「开始生成」) — or under the explicit preference that overrides it in either direction — see The generation gate.
- **Photorealistic by default.** Every image and video prompt opens with the photographic medium lock, and concept-art / illustration / CG wording stays out of it; another art style only when the user names it or a specialized flow pins its own (Kling anime-combat = animation) — Phase 1 → Slots.
- **Portrait realism gate.** A single-person image brief (the person themselves is the deliverable) routes through the cinematic-portrait flow — Specialized flows — instead of compiling ad hoc; this gate is the fallback when one still slipped through. For photorealistic human portraits, apply the realism pass in `references/cinematic-portrait-image.md`: use candid documentary framing and concrete skin / hair / fabric evidence, avoid ad-glamour wording, and prefer mixed directional light. Keep the default face clean — no moles, scars, freckles, or dark spots unless explicitly requested. Eco fast tiers can bias toward smoothing, so disclose that trade-off when one is selected.
- **In-frame text is user-authored — never invent lettering.** The agent never authors words, names, captions, or watermarks into a prompt. Legible in-image text appears only with the user's exact words — quoted, one occurrence, position and orientation stated. A 细节英文信息解析点缀 / 细节英文点缀 tag without the actual words is template filler: render no text, disclose the reading, invite the exact words — see [references/prompt-gate.md](references/prompt-gate.md).
- **One output per request.** Images, video, and audio each generate exactly one item — never several in one call, never several calls in a row — unless the user explicitly asks for more (Phase 1 → Slots). An explicit N is quoted as N and run as N single-output calls, one after another.
- **Video takes minutes.** Keep `task` polling as-is; do not submit duplicates while one is running.
- **Costs are estimates until settled.** Label every pre-generation credit figure as an estimate, in the user's language; report the settled cost after generation and flag eco differences. Never do cost math by hand from the catalog JSON — without a key, estimates are local approximations and the output says so.
- **Prompt limits come from the live catalog, not memory.** The only standing cap is the model entry's `params.prompt.desc`. Incident-derived caps go stale once the service fixes them, so never compress a prompt or pass `--max-prompt-chars` on a remembered or secondhand limit — that silently destroys detail the user asked for. Write the full-detail prompt; only when preflight (`--dry-run`) or a real 400 **in this session** proves a smaller cap, compress (never truncate), flag the loss to the user, and pass `--max-prompt-chars <n>`.
