# Prompt gate — pre-submission prompt quality check

A generation prompt is **billable input**: a vague prompt burns the same credits as a good
one and produces an uncontrollable result. Before building params for any image / video /
digital-human / music generation, classify the user's prompt. If it is conceptual rather
than executable, rewrite it with the user — in **one** confirmation round, never an
interrogation.

## Classify

| | Ready (submit as-is) | Conceptual (gate triggers) |
|---|---|---|
| Shape | A concrete subject plus at least two craft dimensions (action/motion, camera/framing, lighting/mood, style/medium, setting) | An idea or outcome with no depictable specifics |
| Examples | "一只橘猫在雨后的霓虹小巷里慢走，手持镜头跟拍，赛博朋克色调" · "close-up of a barista's hands, morning window light, 35mm film look" | "帮我做个酷炫的产品宣传视频" · "来张高级感一点的海报" · "生成一段猫咪跳舞的视频" |
| Also ready | An edit-mode instruction that names what changes; a reference/i2v request that describes the motion; a prompt the user explicitly pasted as final | Business goals mixed with no visuals ("要能吸引年轻女性下单"); a whole story/novel pasted for a 5-second clip (wrong altitude — compress it) |

Borderline: short but filmable → treat as ready. Rich but aimed at the wrong medium or
length → gate. When the user has already stated "直接生成，别问我" (this session), skip the
gate, make tasteful choices yourself, and list the choices you made when delivering.

## Gate procedure (single round)

1. Say in one line why the current text won't map directly onto the model
   ("这段描述偏概念，直接生成的画面不可控").
2. Propose **one** concrete rewrite in the user's language, following the family patterns
   below and the target model's prompt contract. Present it together with the param
   defaults you intend to submit as a compact plan — defaults: image `aspect_ratio=9:16` +
   resolution 1K, video `aspect_ratio=16:9` + resolution 480p, family-typical duration,
   `generate_audio` per family (see SKILL.md Default params); the user can swap any of
   them in this same round — and, if the model/cost choice is still open, fold that
   question into the same turn so the user answers everything at once.
3. Ask one question: "按这版生成，还是要调整哪里？"
4. Iterate at most twice, then submit the best version with a note ("我按自己的判断微调了
   X，不满意可以重生成"). Do not loop forever on revisions.

## Rewrite patterns per family

- **Video (text-to-video):** subject + action → camera move (push in / pan / orbit /
  handheld / static) → lighting & atmosphere → style references → audio cue when
  `generate_audio` is on. One coherent shot reads better than a montage in one prompt.
- **Video (image-to-video / reference):** the input image carries the scene — describe
  only the *motion and change*. With multiple reference images, bind characters the way
  the model's prompt desc suggests (e.g. Seedance Eco: "参考图1=角色A；参考图2=角色B").
- **Video (first/last frame):** describe the transition between the frames, not the
  frames themselves.
- **Image:** subject + framing (close-up / wide / top-down) + lighting + palette +
  style/medium. One unified mood beats a checklist of adjectives.
- **Image (edit mode):** describe the change only; reference inputs the way the model's
  `referencePromptFormat` specifies (e.g. `<Image 1>`).
- **Music / sound:** genre + mood + instruments + tempo + structure/length.
- **TTS:** the text is the user's content — **never rewrite wording without explicit
  approval**. At most ask about voice/speed when unset; clean up obvious typos only after
  saying so.

## Length limits

- Read the model's `params.prompt.desc` first — several models state their cap there
  (e.g. Seedance: 中文 ≤500 字 / English ≤1000 words).
- No declared cap → write the full-detail prompt. Never compress preemptively from a
  remembered incident or a secondhand "this model takes short prompts" — stale caps go
  away when the service fixes them, and compressing anyway silently destroys detail
  (see SKILL.md Important rules). Pass `--max-prompt-chars <n>` only for a cap proven
  in this session (preflight or a real 400).
- Keep the rewrite inside the limit: compress, do not truncate.
