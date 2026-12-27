# Model selection & cost control

Companion to the interaction protocol in SKILL.md — Phase 1 (collect) and Phase 2 (the ask round) hold the procedure; this file holds the detail behind them.

## Shortlist heuristics

1. **Match the input mode first.** A reference image / video / audio requires a model whose `capability` flags and `modes` cover it (`referenceImage`, `firstFrame` / `lastFrame`, `referenceVideo`, `referenceAudio`); the file slots come from `inputFiles`.
2. **Respect `limits`.** Duration ranges, the resolution and aspect-ratio lists, and reference counts are engine-enforced — don't request beyond them.
3. **Read the positioning.** Each entry's `name` / `description` carries its intended strength (e.g. "30秒直出，精准控制", "适合动画创作，高级感分镜", "Lightweight and efficient, ultra-low cost"). Tier words in the id are capability tiers, not typos: `flash` / `mini` = light and cheap, `pro` = high end.
4. **Budget signals.** "draft / quick test / batch / cheap" (草稿 / 试试 / 批量 / 便宜) → lead with eco and flash/mini picks; "final / hero image / promo / title sequence" (正式 / 头图 / 宣传片 / 片头) → flagship or pro tiers.
5. **At most three** candidates reach the ask round, chosen from the live list for each request — the ids quoted in this skill's examples illustrate syntax and are never a default shortlist. Make the three genuinely different (the recommended pick, a cheaper option, a higher-end option) rather than three near-equivalents. One survivor gets the direct confirm question, never a menu.

## Reading an estimate

`estimate -m a,b,c -p ...` returns one entry per model, in `-m` order:

| Field | Meaning |
|---|---|
| `estimated_cost` | Pre-hold caliber — for a task-based model, exactly what a submit freezes (usage-priced models include the 20% safety uplift) |
| `max_cost` / `chain` | Eco models only: the worst case across the fallback chain, with the per-channel charges (desensitized) |
| `duration_follows` | Modes whose output duration follows the source video — the source is probed server-side |
| `error` | The model could not be priced under these params (unknown id, params outside the billing tiers, empty eco chain) — exactly what a submit would hit; drop the candidate and say so |

- Params you omit fall back to the model's catalog defaults — pass the planned params explicitly.
- Without an API key the command returns a local approximation from catalog pricing and labels it; treat those figures as rougher.

## Eco variants (`-eco`)

An eco model is the economical twin of a base model: same-family visuals, but generation runs across a price-comparison **channel chain** that always picks the cheapest available channel, so its price is dynamic and usually far below the standard model's. Detect it by the `-eco` id suffix (the quick list marks `eco`; the pricing chain is not in the agent projection — quote it with `estimate`).

Its `model` param selects the billing mode: `auto` (default — cheapest channel), `per_second` / `per_call` (lock the billing shape), and on some models `guaranteed` — if every eco channel fails, generation falls back to the official channel **at official list price** (use only when the user must get the output).

Trade-off: eco for drafts, iteration, bulk and cost-sensitive runs; the standard model when the user needs predictable pricing, or when the eco twin lacks a capability the request needs — compare the `capability` flags (some eco variants drop first/last-frame, reference-video or audio output). A stated budget becomes the `--max-credits` ceiling (SKILL.md → Eco cost ceiling).

## Saved defaults & standing consent (preferences file)

Path: `~/.oxwai-media/preferences.json` (Windows `%USERPROFILE%\.oxwai-media\preferences.json`). Create it with normal file tools; never store the API key in it.

```json
{
  "version": 1,
  "updatedAt": "2026-12-27T12:00:00Z",
  "autoGenerate": true,
  "autoGenerateMaxCredits": 50,
  "defaults": {
    "video": { "model": "<model-id>", "params": { "resolution": "480p", "duration": 5 }, "autoGenerate": false }
  },
  "preferEco": true,
  "declined": ["image"]
}
```

- `autoGenerate` — standing consent to generate without a per-request go-ahead (SKILL.md → The generation gate). Resolution order: `defaults.<family>.autoGenerate` when that family entry sets it, else the top-level `autoGenerate`, else off. In the example, images generate on request without a gate; videos still ask.
- `autoGenerateMaxCredits` (optional) — even with consent on, an estimate above this figure goes back through the gate. Absent → no limit.
- `defaults.<family>` — the confirmed plan per media family (`image`, `video`, `tts`, `music`, `audio`, `digital_human`, `tool`). `params` are defaults, not overrides: values the user states explicitly always win.
- `preferEco` — set `true` once the user picks an eco plan; shortlists then lead with eco variants.
- `declined` — families where the user said not to save a default; never offer to save for them again.

Reading it (start of every request): a `defaults.<family>` entry whose id is still in the catalog is adopted silently (SKILL.md → Phase 1); an id that left the catalog → tell the user, re-select, and update the file. Read `autoGenerate` before the generation gate.

Writing it: only when the user asks. "Save as default" → touch only that family's entry. 「以后不用确认」/"don't ask before generating" → turn `autoGenerate` on; 「生成前先问我」/"ask me before generating" → turn it off. Before turning it on, spell out what it means — every later request generates immediately, at the estimate shown in one line — and take a yes first.
