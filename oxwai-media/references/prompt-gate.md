# Prompt gate — pre-submission prompt quality check

A generation prompt is **billable input**: a vague prompt burns the same credits as a good one and produces an uncontrollable result. Before building params for any image / video / digital-human / music generation, classify the user's prompt. If it is conceptual rather than executable, rewrite it with the user — in **one** confirmation round, never an interrogation.

Whatever the family or flow, the deliverable is **one prompt in a fenced code block**, composed for the planned aspect ratio — the default (image 9:16, video 16:9) when the user gives none. Variants only on explicit request.

## Classify

| | Ready (submit as-is) | Conceptual (gate triggers) |
|---|---|---|
| Shape | A concrete subject plus at least two craft dimensions (action/motion, camera/framing, lighting/mood, style/medium, setting) | An idea or outcome with no depictable specifics |
| Examples | "一只橘猫在雨后的霓虹小巷里慢走，手持镜头跟拍，赛博朋克色调" · "close-up of a barista's hands, morning window light, 35mm film look" | "帮我做个酷炫的产品宣传视频" · "来张高级感一点的海报" · "生成一段猫咪跳舞的视频" |
| Also ready | An edit-mode instruction that names what changes; a reference/i2v request that describes the motion; a prompt the user explicitly pasted as final | Business goals mixed with no visuals ("要能吸引年轻女性下单"); a whole story/novel pasted for a 5-second clip (wrong altitude — compress it) |

Borderline: short but filmable → treat as ready. Rich but aimed at the wrong medium or length → gate. When the user has already stated "just generate it, don't ask" / "直接生成，别问我" (this session), skip this prompt gate — make tasteful choices yourself and list them — but the generation gate in SKILL.md still applies wherever the family asks (video / digital human, or a family switched to confirming). For an image / audio brief under the family consent default (on), that skip is the standing behavior: draft, disclose, generate. A ready prompt with no style stated still gets the medium lock as its first clause; a prompt that already names a style keeps it.

## Gate procedure (single round)

1. Say in one line, in the user's language, why the current text won't map directly onto the model ("this brief is still conceptual — generating it as-is gives uncontrollable results").
2. Propose **one** concrete rewrite in the user's language — in a fenced code block, composed for the planned ratio — following the family patterns below and the target model's prompt contract. It goes into block ③ of the ask round (SKILL.md → Phase 2), next to the param plan ② and the model quote ①, so the user answers everything at once.
3. The round's closing line already invites changes. Iterate at most twice on feedback; then present the latest version as final and wait for the go-ahead — never loop forever, and never generate a revision the user has not seen. **Ending by family consent**: an image / audio brief (consent on by default) delivers the rewrite with the one-line ★ plan and generates immediately; only consent-off families (video / digital human, or a family switched to confirming) wait for the marker (SKILL.md → The generation gate).

## Rewrite patterns per family

- **Vague aesthetic tags add substance, never named elements.** Template tags (大师杰作 / 大片高级感 / 电影美学 / 细节英文信息解析点缀 …) translate into photographic substance — medium lock, grain, halation, soft focus, contrast, texture wording — never into a new concrete element the user did not name. The agent designs the scene under disclosure; it never authors **words**: no invented English annotations, names, captions, or watermarks.
- **In-frame text — the words are the user's, never the agent's.** Legible in-image text appears only with the user's exact words — quoted (`reading "Maison Bleu"` because the user named it), one occurrence, position and orientation stated. A 细节英文信息解析点缀 / 细节英文点缀 / lettering-accent tag **without the actual words is template filler**: render **no text**, disclose the reading in the plan line, and invite the exact words; only at the user's confirmed choice may it become faint illegible out-of-focus lettering fragments as texture. An invented word rendered legibly — even a fitting one — is a failed delivery, not a flourish.
- **Default style.** Lock photorealistic photography into the first clause ("Photorealistic photograph, shot on …" / 「写实摄影，实拍」) and keep concept-art, illustration, and CG wording out; another art style only when the user names it or the flow pins one (SKILL.md → Phase 1 · Slots).
- **Video (text-to-video):** subject + action → camera move (push in / pan / orbit / handheld / static) → lighting & atmosphere → style references → audio cue when `generate_audio` is on. One coherent shot reads better than a montage in one prompt.
- **Video (image-to-video / reference):** the input image carries the scene — describe only the *motion and change*. With multiple reference images, bind characters the way the model's prompt desc suggests (e.g. Seedance Eco: "参考图1=角色A；参考图2=角色B").
- **Video (first/last frame):** describe the transition between the frames, not the frames themselves.
- **Image:** subject + framing (close-up / wide / top-down) + lighting + palette + style/medium. One unified mood beats a checklist of adjectives. **8K / 4K / 超高清 in the brief are quality intent by default** — strip the tag from the rewrite (quality lives in the medium lock, the concrete texture and grain wording), keep the resolution at the slot default, disclose the reading in the plan line; a firm size reading (分辨率 / 尺寸 / resolution / pixels attached, or stated as the deliverable's spec) is the blocking size question (SKILL.md → Phase 1 · Slots), the K-tier quoted against the default, never submitted silently.
- **Image (edit mode):** describe the change only; reference inputs the way the model's `referencePromptFormat` specifies (e.g. `<Image 1>`).
- **Music / sound:** genre + mood + instruments + tempo + structure/length.
- **TTS:** the text is the user's content — **never rewrite wording without explicit approval**. Voice and speed take the model's catalog defaults, shown in block ② like any other slot; clean up obvious typos only after saying so.

## Length limits

- Read the model's `params.prompt.desc` first — several models state their cap there (e.g. Seedance: Chinese ≤500 chars / English ≤1000 words).
- No declared cap → write the full-detail prompt. Never compress from a remembered or secondhand limit, and pass `--max-prompt-chars <n>` only for a cap proven in this session (SKILL.md → Important rules).
- Keep the rewrite inside the limit: compress, do not truncate.
