---
name: kling-anime-combat
description: Take a rough idea, sketch, or draft to a submitted Kling 4.5 anime-combat video task — moderation-safe prompt compile (visual translation of IP, zero proper nouns, safe action words), four-act storyboard, sakuga grammar (receiver three states, smear / impact frames), sound-picture sync, eco-first model pick, 480p draft then 1080p final. Use when the user wants an animated fight / duel video on Kling — 可灵, kling 4.5, 动漫打斗, 动画打斗, 动画对决, 二次元打斗, 作画, anime fight, anime combat, sakuga — including fan-made (二创) combat of film / game IP, or when a combat prompt keeps getting rejected by moderation. Live-action or non-combat Kling briefs and general video generation take the generic video path, not this skill.
---

# Kling anime-combat video (可灵动漫打斗)

Take a rough idea, sketch, or draft all the way to a submitted Kling 4.5 task — a moderation-safe, style-stable, legibly directed animated fight. The full procedure — live model resolution (eco first), the six-step prompt compile with the anime-combat direction layer, reference strategies, the pre-delivery self-check, and rejection triage — is in [references/method.md](references/method.md). **Read it first and follow it end to end**; never improvise a combat prompt from generic patterns.

## When to use

Enter on an animated fight / duel / showdown brief — 可灵 / Kling / kling 4.5 plus 动漫打斗 / 动画打斗 / 动画对决 / 二次元打斗 / 作画 / anime fight / anime combat / sakuga — including fan-made (二创) combat of film or game IP. Also enter when a combat prompt keeps getting rejected by moderation and the user asks for help.

Do not enter for live-action combat or non-combat Kling briefs — that is the generic video path (method.md Steps 1-4 + Step 6 can still structure such a prompt if it is loaded), and not for general video generation with no combat intent.

## Engine — oxwai-media

All engine mechanics — runner detection, the model catalog and params contract, `estimate` quoting, `--dry-run` preflight, the generation gate (video confirms via 「开始生成」), reference upload (`apply`), and async polling — run through the **oxwai-media** skill; load its SKILL.md and use its CLI. `<oxwai>` in method.md stands for that skill's scripts directory (`node <oxwai>/oxwai.mjs ...`). This skill owns only the compile method and its defaults — the eco-first model pick, 16:9, duration default, 480p draft then 1080p final, one output per run.
