---
name: micro-expression-video
description: Compile facial micro-expression control blocks for AI video — muscle-region directives with 0-10 intensities (颧大肌 / 眼轮匝肌 / 口轮匝肌), three-layer emotion stacking (base / situational / social mask), asymmetry and micro-imperfections, breathing and aliveness, frame-level per-second timing, speech lip-shapes. Use when a video brief is about facial performance or expression control — 微表情, 表情控制, 面部表演, 眼神戏, 口型, 唇形同步, 强颜欢笑, 假笑, 表情僵硬, 蜡像感, 塑料脸, micro-expression, facial expression, lip sync, stiff face, fake smile, plastic face — or when the user says a generated face looks stiff, fake, or waxy. General video generation that does not center on facial performance takes the generic video path.
---

# Micro-expression video (微表情视频)

Compile plain-language emotion — even a phrase like 强颜欢笑 or "guilty eyes" — into an executable expression-control block: facial-muscle directives with intensities, three-layer emotion stacking, asymmetries, breathing, and per-second timing, embeddable into any video prompt. The full methodology — the nine-step compile, the muscle atlas, the emotional-word lookup, the output contract, and failure diagnosis — is in [references/method.md](references/method.md). **Read it first and follow it end to end**; never output bare emotion words.

## When to use

Enter when the brief is about controlling a character's facial expression / micro-expression / lip sync in an AI video — 微表情 / 表情控制 / 面部表演 / 眼神戏 / 口型 / 唇形同步 / 强颜欢笑 / 假笑 / 表情僵硬 / 蜡像感 / 塑料脸 — or when the user says a generated face looks stiff, fake, or waxy.

Do not enter for general video generation whose subject is not facial performance — that is the generic video path; and with no human face in the input at all, do not force an expression arc.

## Engine — oxwai-media

All engine mechanics — runner detection, the model catalog and params contract, `estimate` quoting, `--dry-run` preflight, the generation gate (video confirms via 「开始生成」), face-reference upload (`apply`), and async polling — run through the **oxwai-media** skill; load its SKILL.md and use its CLI. `<oxwai>` in method.md stands for that skill's scripts directory (`node <oxwai>/oxwai.mjs ...`). This skill owns only the compile method and its defaults — 5 s, 16:9, 480p, photorealistic, no dialogue, static chest-up close-up, model choice fully open.
