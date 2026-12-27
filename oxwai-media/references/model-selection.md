# Model selection & cost control

Two entry points — the user named a model, or they didn't — plus a saved-defaults
mechanism so a confirmed plan is reused silently afterwards. In every path, cost figures
you show the user come from `oxwai estimate` (server-side, pre-hold caliber), are always
labeled an **estimate** (预估), and are never invented.

## The estimate command

```bash
node scripts/oxwai.mjs estimate -m <model>[,<model>...] [-p resolution=480p] [-p duration=5] [--max-credits <n>] [--json]
```

- Free read — no billable call, nothing is charged. With the API key set it calls the
  server estimate API (`POST /api/v1/models?type=media&action=estimate`) and returns the
  **pre-hold caliber**: `estimated_cost` is what a task-based model would freeze on
  submit (usage-priced models include the 20% safety uplift), `max_cost` is the worst
  case across the eco fallback chain, and `duration_follows` modes get their source
  video probed server-side. Eco models also carry the desensitized `chain` (channel
  numbers + per-channel charge). Params you omit fall back to the model's declared
  defaults server-side.
- **Multiple models in one call** via commas: the output array aligns with the `-m`
  order; a model that cannot be priced under the current params (unknown id, params
  outside the billing tiers, empty eco chain) returns `{model, error}` without blocking
  the others — and that error is exactly what submitting that model would hit, so it is
  selection signal, not noise.
- `--max-credits <n>` pre-checks the eco ceiling: channels above it drop out of the
  estimate the same way they drop out of execution; an error/empty chain means the cap
  is too low for those params.
- Without an API key the command falls back to a local approximation from catalog
  pricing (rates × duration) and labels itself so — treat those numbers as rough and
  prefer configuring the key.

## Eco variants (`-eco`)

An eco model is the economical twin of a base model: same-family visuals, but generation
runs across a price-comparison **channel chain** that always picks the cheapest available
channel, so its price is dynamic and usually far below the standard model's. Detect them
by the `-eco` id suffix (the quick `models` list also prints an `eco` marker); they carry
an `ecoChain` array instead of `costDetail`.

Their `model` param selects the billing mode: `auto` (default, cheapest channel,
recommended), `per_second` / `per_call` (lock the billing shape), and on some models
`guaranteed` — if every eco channel fails, generation falls back to the official channel
**at official list price** (use only when the user must get the video).

**Cost ceiling.** The user can cap an eco run: `task ... --max-credits <n>` excludes
channels priced above n from execution and fallback, and the pre-hold stays within the
cap — the generation either runs inside the budget or fails instead of billing more than
the user accepted. Pre-check with `estimate ... --max-credits <n>` first (same params);
an error means no channel fits the budget at those params. Translate explicit budgets
("不要超过 100 积分") into `--max-credits 100` and say so in one line; never invent a cap.

Trade-off guidance: eco for drafts, iteration, bulk and cost-sensitive runs; the standard
model when the user needs predictable pricing, or when the eco twin lacks a capability the
request needs — compare the `capability` flags (some eco variants drop first/last-frame,
reference-video or audio output).

## Path A — the user named a model

1. Resolve the exact id from `models` (user-facing names like "Seedance 2.5" map onto the
   `seedance` series; `flash` / `pro` / `mini` are distinct capability tiers, not typos —
   confirm only when genuinely ambiguous).
2. **Eco-twin check:** look up `<id>-eco` in the catalog (and if the user named an eco id,
   the non-eco `<id minus -eco>`). When a twin exists, do **not** silently pick either:
   run **one** `estimate -m <id>,<id>-eco` call with the resolution/duration you plan to
   submit (a single request prices both) and show a two-row comparison — model, estimated
   cost, worst case, pricing type, one-line trade-off — then let the user choose. Fold
   this question into the prompt-gate round when both are pending, so the user answers
   once. If the user picks the eco twin and mentions a budget, apply the ceiling flow
   above.
3. No twin → **single candidate, confirm — don't menu.** Price the named model with
   `estimate`, then ask one direct question — 「是否使用 `<model>` 生成？预估 ≈N 积分」
   (in the user's language; include the eco `max_cost` worst case when it applies) — and
   proceed on confirmation. Fold it into the prompt-gate round when that round is still
   pending. A menu of one is an interrogation, not a choice.

## Path B — no model named

1. **Family** from the output medium (see the families table in [models.md](models.md)).
2. **Required capabilities** from the request: reference image/video/audio inputs, first/
   last frame, audio output, >30s duration, 4K — check each candidate's `capability` flags
   and `limits`/`modes`. Read the catalog `name`/`description` positioning lines (e.g.
   "30秒直出，精准控制", "适合动画创作，高级感分镜", "2K多模态参考") — they carry the model's
   intended strengths.
3. **Budget signals:** "草稿 / 试试 / 批量 / 便宜" → lead with eco and flash/minimax-h3-eco
   class picks at modest resolution; "正式 / 头图 / 宣传片 / 片头" → flagship or pro tiers.
4. **Single survivor → confirm, don't menu.** If the capability filters leave exactly one
   usable model, skip the options menu entirely: price it with `estimate`, then ask one
   direct question — 「是否使用 `<model>` 生成？预估 ≈N 积分」 (in the user's language;
   for eco models include the `max_cost` worst case) — and proceed on confirmation. Fold
   it into the prompt-gate round when that round is still pending.
5. **Compose the quote menu (two or more survivors) — 询价:** price them in **one batched
   `estimate -m a,b,c` call** at the planned params — the defaults are image `9:16` @ 1K /
   video `16:9` @ 480p unless the user stated otherwise (see SKILL.md Default params) —
   then present a recommendation plus at most two alternatives (one cheaper, one
   higher-end) as a numbered quote list: model, estimated cost (`max_cost` too for eco),
   one-line reason each.
6. **Ask, don't appoint.** With two or more viable candidates the user always chooses —
   show the quote list and wait. In the same round invite a spend ceiling
   (「需要设积分上限吗？需要的话我按 `--max-credits` 提交」); an explicit budget
   ("不要超过 100 积分") becomes `--max-credits 100`. The only license to decide yourself
   is an explicit delegation ("你定" / "随便" / "直接生成" / "挑最便宜最快的就好") — then
   state the pick and reason in one line. A small estimate (≲50 credits) or a rushed tone
   ("快点") is **not** delegation and never authorizes skipping the menu. Never present
   more than three options.

## Saved defaults (preferences file)

Path: `~/.oxwai-media/preferences.json` (Windows `%USERPROFILE%\.oxwai-media\preferences.json`).
Create it with normal file tools; never store the API key in it.

```json
{
  "version": 1,
  "updatedAt": "2026-12-22T00:00:00Z",
  "defaults": {
    "video": { "model": "seedance-2.5-eco", "params": { "resolution": "720p", "duration": 5 } }
  },
  "preferEco": true,
  "declined": ["image"]
}
```

- `defaults.<family>` — confirmed plan per media family (`image`, `video`, `tts`, `music`,
  `audio`, `digital_human`, `tool`). `params` are defaults, not overrides: values the user
  states explicitly always win.
- `preferEco` — set `true` once the user picks an eco plan; recommendation flows then lead
  with eco variants.
- `declined` — families where the user answered "no" to saving a default; never re-ask
  them (unless the user volunteers a change).

Reading it (start of every request): if `defaults.<family>` exists, verify the model id is
still in the live catalog (`models`) — ids come and go. Present → adopt silently, with one
line ("使用你之前确认的默认方案 video=seedance-2.5-eco"), and skip Path A/B. Absent from the
catalog → tell the user, re-select, and update the file.

Writing it: only after the user makes an **explicit choice among presented options**, ask
once — "以后这类生成都默认用这个方案吗？" Yes → write/update the file (touch only that
family); no → record the family in `declined`. When you decided yourself without asking
(Path B step 6), do not offer to save unless the user says they like the result.
