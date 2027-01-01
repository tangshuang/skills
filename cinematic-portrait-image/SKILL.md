---
name: cinematic-portrait-image
description: Compile cinematic-quality photographic portrait prompts — seven-segment method (subject anchor, caught-mid-action, gaze and micro-expression, beauty look and wardrobe fabric, story props, micro-scene and directional light, focal length and film stock), mandatory realism pass against AI-plastic skin, face-lock mode for reference photos, Jiangnan 新中式 / European tea-party / modern registers, temperament translation, same-person serial shoots. Use when the user explicitly asks for a cinematic or stylized portrait — 电影感人像, 胶片感, 人像摄影大片, 电影感写真, 新中式人像, 江南人像, 洛丽塔, 茶会, 锁脸, 同人连拍, cinematic portrait, film portrait, female portrait, face lock — or asks to fix a portrait that came out stiff, fake, or AI-plastic. A plain portrait or single-person image brief with no cinematic or stylized intent is NOT this skill — use the generic image-generation path.
---

# Cinematic portrait image (电影感人像生图)

Take one rough line — "a girl on a Paris street", "江南烟雨里撑伞回头" — all the way to a generated cinematic-quality portrait. The full methodology — the seven-segment compile, the realism pass, face-lock mode, the register and temperament libraries, serial shoots, and failure diagnosis — is in [references/method.md](references/method.md). **Read it first and follow it end to end**; do not improvise from generic prompt patterns.

## When to use

Enter only on an **explicit cinematic or stylized portrait intent** — a register keyword in the brief (电影感人像 / 胶片感 / 人像摄影大片 / 电影感写真 / 新中式人像 / 江南人像 / 洛丽塔 / 茶会 / 锁脸 / 同人连拍 / cinematic portrait / film portrait / female portrait / face lock), a reference-photo face-lock shoot, a same-person serial shoot, or a request to diagnose a portrait that came out stiff, fake, or AI-plastic.

Do **not** enter on a plain portrait or single-person image brief with no cinematic or stylized intent (生成人像 / 生成人物 / 画一个少女 / a woman in a café …) — that is the generic image-generation path, which already locks photorealistic photography by default. Anime / illustration / 3D portraits enter only when the user names that art style.

## Engine — oxwai-media

All engine mechanics — runner detection, the model catalog and params contract, `estimate` quoting, `--dry-run` preflight, the generation gate (image family consent is on by default), reference upload (`apply`), and downloads — run through the **oxwai-media** skill; load its SKILL.md and use its CLI. `<oxwai>` in method.md stands for that skill's scripts directory (`node <oxwai>/oxwai.mjs ...`). This skill owns only the compile method and its defaults — 9:16 · 1K, one prompt in a code block, one image per request, model choice fully open.
