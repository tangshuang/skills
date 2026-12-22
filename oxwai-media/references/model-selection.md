# Model selection & cost control

Two entry points — the user named a model, or they didn't — plus a saved-defaults
mechanism so a confirmed plan is reused silently afterwards. In every path, cost figures
you show the user come from `oxwai estimate` (deterministic catalog math), are always
labeled an **estimate** (预估), and are never invented.

## The estimate command

```bash
node scripts/oxwai.mjs estimate -m <model> [-p resolution=1080p] [-p duration=5] [--json]
```

- No billable call, no API key needed. Omitted params fall back to the model's declared
  defaults, and the output says which values were assumed.
- Computes from `costDetail` tiers (per-resolution rates × duration, plus additive
  approximations) or, for `-eco` models, from the `ecoChain` channel rates (cheapest
  channel at runtime × duration) — a **range**, because eco pricing is dynamic.
- It does not model two-phase draft modes (`reference_id=draft*`) or the
  `model=guaranteed` official-price fallback; when those apply, say so in words.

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
   run `estimate` for both with the resolution/duration you plan to submit and show a
   two-row comparison — model, estimated cost, pricing type, one-line trade-off — then let
   the user choose. Fold this question into the prompt-gate round when both are pending,
   so the user answers once.
3. No twin → proceed with the named model.

## Path B — no model named

1. **Family** from the output medium (see the families table in [models.md](models.md)).
2. **Required capabilities** from the request: reference image/video/audio inputs, first/
   last frame, audio output, >30s duration, 4K — check each candidate's `capability` flags
   and `limits`/`modes`. Read the catalog `name`/`description` positioning lines (e.g.
   "30秒直出，精准控制", "适合动画创作，高级感分镜", "2K多模态参考") — they carry the model's
   intended strengths.
3. **Budget signals:** "草稿 / 试试 / 批量 / 便宜" → lead with eco and flash/minimax-h3-eco
   class picks at modest resolution; "正式 / 头图 / 宣传片 / 片头" → flagship or pro tiers.
4. **Compose the menu:** filter by capability, estimate each survivor at the planned
   params, then present a recommendation plus at most two alternatives (one cheaper, one
   higher-end) with estimated costs and a one-line reason each.
5. **Decide vs ask:** when the estimate is small (≲50 credits) or the user asked for
   something quick, just decide and state the pick and reason in one line. Otherwise ask
   with the menu. Never present more than three options.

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
(Path B step 5), do not offer to save unless the user says they like the result.
