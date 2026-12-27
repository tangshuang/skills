# Micro-expression video creation (微表情视频)

> **Source**: adapted for oxwai-media from the `micro-expression-video-prompt` skill
> (SKILL + muscle atlas + examples). This file is self-contained: it takes one rough line —
> "a forced smile", "guilty eyes" — all the way to a generated video through the Oxwai
> catalog.

## When to load this

The user wants to control a character's **facial expression / micro-expression / lip sync**
in an AI video, or complains the output looks stiff, fake, formulaic. Triggers: 微表情,
表情控制, 面部表演, 眼神戏, 口型, 唇形同步, 强颜欢笑, 假笑, 塑料脸, 表情僵硬, 蜡像感,
呆滞, "micro-expression", "facial expression", "lip sync", "stiff face", "fake smile",
"plastic face", "wax figure", "frozen stare". Also enters when a video brief centers on a
face close-up performance, with or without dialogue.

If the input has no human face at all (empty scenery, pure objects, distant action), don't
force an expression arc — ask for the emotional intent or the facial shot requirement.

## Model selection (fully open) + quote stage (询价)

**Model choice is completely open — the methodology is engine-agnostic.** The compiled
expression block embeds into any video model's prompt (t2v) or rides on a face reference
image (i2v). The catalog is the single source of truth; re-resolve every time.

1. **Pull the live list, let the user choose.** `models --type video` → the video entries
   (quick list prints `taskBased`, series, eco markers, cost ranges); `models --json` for
   each candidate's full params contract. The user names a model → resolve the exact id
   (Path A). No model named → recommend per [model-selection.md](model-selection.md):
   capability fit (reference-image support matters when a face/identity reference is given:
   check `inputFiles` and `capability` flags), quote the shortlist, at most three options,
   single survivor → the direct confirm question. **The user's pick always wins.**
2. **Quote stage (询价) — mandatory before anything billable**: one batched
   `estimate -m a,b[,c]` with the planned `duration`/`resolution` (the default setup is
   5 s @ 480p, `aspect_ratio=16:9` — offer to adjust in the same round; eco models are
   dynamic — report the range and worst case). Server-side pre-hold caliber
   with the key; labeled local approximation without.
3. **Adapt to the chosen model's contract**: duration range, resolution tiers, the
   reference-image slot for i2v (e.g. `first_frame_url` / `image` / `reference_image_urls` —
   read `inputFiles`), `taskBased` (video models are task-based → `task`), and the prompt
   cap. The expression block targets ≤1200 chars; when it embeds into a larger prompt, the
   total must fit the entry's advertised cap — compress prose, never delete muscle
   intensities, asymmetries, or timing.

## The compile method

Mission: compile plain-language emotion — even a phrase like 强颜欢笑 or "guilty eyes" — into
**executable facial-muscle directives + frame-level timing**, producing an expression-control
block that embeds directly into any video prompt. Never output bare emotion words ("happy",
"sad", "shocked").

Three pillars, all mandatory:

- **Muscle executability** decides "does it act like a real person": every expression lands
  on concrete muscle regions, direction, and 0-10 intensity, plus asymmetry and
  micro-imperfections — killing template smiles and plastic faces.
- **Frame-level timing** decides "is it alive": write the expression arc per second
  (onset → change → freeze → collapse → recover); the final segment keeps natural
  micro-motion — a frozen still ending is forbidden.
- **Breathing & aliveness** decides "wax figure or living human": shoulders and chest rise
  with breath, loose hair stirs, blinks have a rate — the prettiest face without this layer
  is a wax figure.

Language: muscle names are written in **Chinese characters with an optional English gloss**
(额肌 frontalis) in both language versions — models parse the concrete region + intensity
reliably. Chinese 【】 block headers and their English equivalents both work; keep one
language consistent within a prompt.

### Input tiers (classify before acting)

| Tier | Signs | Strategy |
|---|---|---|
| **Ultra-rough** | A phrase: "强颜欢笑", "write me guilty eyes" | Map directly via the emotional-word lookup + default settings; deliver with **zero questions** |
| **Rough** | Emotion plus some context (character, trigger, dialogue, duration) | Keep the user's elements; fill gaps from the default settings and disclose in one line outside the code block |
| **Complete** | An existing expression prompt or a full prompt with an expression section | Diagnose-and-refine: validate against the non-negotiables and self-check, keep the user's structure, fix only missing muscles / missing timing / symmetrized plasticity — no full rewrite unless asked |

**Question discipline**: only three decisive ambiguities, asked once (max 3 plain questions):
① is there dialogue and what is it (decides the speech block); ② target duration (decides the
timing table); ③ realistic / anime / 3D (decides the imperfection scale). The ultra-rough tier
asks none — defaults: no dialogue, 5 s, `aspect_ratio=16:9`, `resolution=480p`,
chest-up close-up, realistic-scale imperfections (surface them in the quote round;
the user can swap any of them there).

### Default settings (ultra-rough input uses these directly)

- **Duration**: 5 s; the user's value wins.
- **Camera**: chest-up or face close-up, shallow DOF, focus locked on the eyes; **camera
  locked static, no push-in** — aliveness comes from the expression, not the camera; a push
  ruins the mood. Lighting written as its effect on the face (direction + contrast).
- **Beat**: a single expression beat — one emotional onset + one visible change (turn,
  deadlock, or dissolution); no multi-plot stuffing. ~3 s between emotional turns: faster
  reads as twitching, slower as standby; at most 2 turns within 5 s.
- **Dialogue**: none by default — the mouth keeps the L2 default tension; enable the speech
  stack only when the user mentions lines or an audio reference.
- **Imperfection scale**: realistic 3-4 micro-imperfections; anime/3D reduces to 2 and
  enlarges their amplitude.

### Non-negotiable principles

| Failure | Practice |
|---|---|
| Template fake smile / fake cry | Muscle regions + intensity numbers, never piles of emotion adjectives |
| Plastic face | Mandatory asymmetry and micro-imperfections (≥3 items) |
| Wax face (pretty but motionless) | Breathing & aliveness layer: shoulders/chest micro-rise, hair stirring; final frames still naturally micro-moving |
| Over-acted, too "performed" | **Halve the amplitude**: a plainly translated emotional word takes half intensity — underplay beats overplay; "make her smile" writes 嘴角上扬 only, never a beaming smile |
| Fake talking mouth | Separate mouth-muscle and per-clause lip-shape block; brow/eye tension never resets to zero while the mouth opens |
| Expression frozen all segment | Per-second expression arc; every change carries a transition verb |

### The nine-step compile

1. **Collect input**: face reference image (yes/no), realistic/anime/3D, duration, speaking
   (lines or audio reference), camera, original intent (keep the user's words for the
   intent-mapping line outside the block).
2. **Parse the emotional description into structured intent** (internal; summarized into
   the output): [scene trigger] what event causes the change · [expression goal] what the
   audience should feel (one sentence) · [intensity] subtle 1-3 / moderate 4-6 / strong 7-9
   / theatrical 10 · [duration] fleeting / held / gradually fading · [speaking] yes/no; if
   yes, quote the line or tone (rushed / choking / cold sneer).
3. **Three-layer emotion stacking** — 1-2 muscle-anchored sentences per layer, never "I am
   sad":

   | Layer | Meaning | Writing keys |
   |---|---|---|
   | **L1 底色 base** | character / long-term state (exhausted, wary, gentle) | baseline muscle tone: 眉间 glabella, 睑裂 palpebral fissure, default mouth-corner position |
   | **L2 情境 situational** | current plot emotion (wronged, smug, guilty) | the main expression's active muscle combination |
   | **L3 社交面具 social mask** | hiding / pretending / holding up (强颜欢笑, feigned calm) | **contradictory muscles** against L2: e.g. L2 mouth corners lift but L3 眼轮匝肌 orbital part stays tight |

   All three layers appear **simultaneously** with the conflict stated ("嘴角上扬 4/10, but
   眼轮匝肌 still contracted 6/10 — a held-up smile"). When no mask layer exists, write
   explicitly "L3 面具: none, L1 and L2 aligned".
4. **Muscle-region control**: use the atlas region IDs and terms below; each active region
   gets `region | action direction | intensity 0-10 | hold time or start-end`. Cover per
   expression: brow (额肌, 皱眉肌, 降眉间肌), eye (眼轮匝肌, 睑裂), cheek (颧大/小肌, 提上唇肌),
   nasolabial, mouth (口轮匝肌, 颏肌, 下唇方肌); strong emotion adds 颈阔肌. **Forbidden** to
   write "eyes widen" or "smiles happily" instead of region entries. The **eye-gaze layer is
   the aliveness switch**: gaze patterns (looks away then sneaks back / slowly raises to
   meet the lens / eyes down / sideways glance / fixed stare) and blink rate (slower =
   smitten focus; single light blink = playful; fast = nervous) via the gaze-verb table —
   **never** adjectives like "pleading" or "tender".
5. **Asymmetry & imperfections** — at least 3 per prompt, chosen to fit the logic: left/right
   brow height or intensity差 ≥2 levels · one mouth corner higher/tighter (state the side) ·
   one eye closes 2-4 frames earlier · lower lip / mouth-corner micro-tremor at 0.5-1 Hz ·
   one eye slightly off-axis breaking symmetric gaze · unilateral nostril flare · one
   nasolabial fold deeper · the expression starts on one side and propagates 3-8 frames
   late. Write in natural language: "右侧颧肌 lifts first, the left follows ~0.1 s late,
   mouth corners right-high-left-low by about 15%".
6. **Breathing & aliveness** (the wax-figure antidote; mandatory within the expression
   close-up frame): shoulders rise faintly with breath · chest rises naturally · loose hair
   stirred by breath · cheek flush only extremely faint (≤2/10 — stronger contrast instantly
   reads fake) · optional single light swallow (Adam's apple / 颈阔肌 2/10). The breath rhythm
   persists through the whole clip and never zeroes out at emotional turns.
7. **Speech muscles & per-clause lip shapes** (only when the character speaks or an audio
   reference exists): use the speech stack (口轮匝肌, 颏肌, 下颌开合, 颊肌) and write lip intent
   per clause (no IPA needed): aperture (closed / slightly parted / half open / wide) · lip
   shape (spread / rounded / grinning / pursed) · jaw (still / slight drop / clear drop) ·
   sentence-initial pre-shaping and sentence-final closing (abrupt / gradual / slightly
   parted with residual breath). **Expression decouples from lip shape**: while the mouth
   moves, brow/eye/cheek keep their L1-L3 tension — no "talking face" reset to neutral.
8. **Frame-level timing**: for duration T, write one row per second (or user-specified
   nodes): `[interval]: [muscle snapshot] → [transition verb] → [next state]`; transition
   verbs are mandatory (缓升 slowly rises · 骤收 snaps shut · 僵住 0.3 秒后崩塌 freezes 0.3 s
   then collapses · 先抑后扬 suppressed then lifts). Segments don't overlap and sum to the
   total. **Ending discipline**: the last segment keeps natural micro-motion (breath rise /
   micro-tremor / blink / hair) — never end fully still or freeze-frame; a dead ending
   wastes everything before it.
9. **Assemble & self-check**: build per the output contract, run the final checklist,
   deliver.

### Emotional-word → muscle quick lookup

| User says | Priority muscles & parameters |
|---|---|
| 尴尬 awkward | 颧肌 mild (3), 口轮匝肌 stretched, gaze averted, one-sided brow raise |
| 强颜欢笑 forced smile | 颧大肌 (4-5) + 眼轮匝肌 orbital not relaxing (5-6), 颏肌 tense |
| 心虚 guilty | rapid horizontal eye sweeps, asymmetric mouth-corner pull, a swallow (Adam's apple / 颈阔肌 light) |
| 憋笑 suppressing laughter | 口轮匝肌 pressing lips, 鼻肌 wrinkle, 眼轮匝肌 palpebral squeeze, optional shoulder tremor |
| 失望 disappointed | 颧肌 released, 口角降肌, upper lid droops 2-3 mm, exhale mouth shape |
| 愤怒克制 restrained anger | 皱眉肌 (6-7), 睑裂 narrowed, 口轮匝肌 pressed tight, jaw clenched shut |
| 释然 relieved | 眉间 released, long-exhale mouth, 眼轮匝肌 slowly relaxing, mouth corners symmetrically slightly up |
| 鄙夷 contempt | one-sided mouth corner raised or lowered + unilateral squint + gaze turned away |
| 惊愕 stunned | 额肌 lifts (5) + 睑裂 wide + slightly open rounded mouth, ≤1.5 s then falls back |
| 悲恸 grief | 眼轮匝肌 orbital (6) + 口角降肌 (5) + 颏肌 trembling + 颈阔肌 (3) |
| 叹息 sigh | lids low, gaze down (睑裂 half-drooped 2-3), one exhale with shoulders sinking slightly, lips lightly pressed (P1 2), hair stirring on the exhale |
| 害羞 shy | gaze dodges then sneaks back, lids half-drooped, smile suppressed (M1 2-3 pressed down by P1), cheek flush ≤2 |
| 心动 smitten | gaze slowly rises to meet the lens, blinks slow down, mouth corners lift bit by bit (M1 3 缓升), eyes brighten (U4 palpebral 2-3) |
| 娇嗔 playful pout | head tilted, mouth corners lifting with a slight pout (M1 3 + one-sided P3 2), gaze at the lens with a smile, one light blink |

Intensities in the table already follow **halve-the-amplitude**: a plainly translated
emotional word takes half intensity, underplay over overplay — amplitude too large reads
fake, small reads true.

## Muscle atlas (region tables)

Write **Chinese muscle name + optional English**, with **intensity 0-10** and
**direction/symmetry**.

### Intensity scale

| Level | Visual effect |
|---|---|
| 0 | fully relaxed, inactive |
| 1-2 | barely perceptible, visible only in near close-up |
| 3-4 | natural everyday micro-expression |
| 5-6 | clearly readable moderate expression |
| 7-8 | strong emotion, slightly exaggerated yet credible |
| 9-10 | stage / comic exaggeration — use sparingly |

### Upper face (上脸区)

| ID | Term | English | Main action | Example phrasing |
|----|------|---------|-------------|------------------|
| U1 | 额肌 | frontalis | whole brow lifts, forehead lines spread | 额肌 lifts 3/10, brow peaks shifting outward |
| U2 | 皱眉肌 | corrugator | brows squeeze inward-down | 皱眉肌 6/10, faint 川-shaped glabella crease |
| U3 | 降眉间肌 | procerus | glabella skin pulls down | 降眉间肌 4/10, nose-root fold |
| U4 | 眼轮匝肌·睑部 | OO palpebral | gentle squint, true-smile eye squeeze | 睑部 5/10, lower lid slightly raised |
| U5 | 眼轮匝肌·眶部 | OO orbital | eyes shut tight, laugh lines, pain squint | 眶部 7/10, crow's feet radiating |
| U6 | 睑裂 | palpebral fissure | opening widens / narrows | 睑裂 narrowed 20%, drooping upper-lid feel |

### Mid face (中脸区)

| ID | Term | English | Main action | Example phrasing |
|----|------|---------|-------------|------------------|
| M1 | 颧大肌 | zygomatic major | mouth corners lift toward the ears | 颧大肌 5/10, corners rising |
| M2 | 颧小肌 | zygomatic minor | upper lip lifts, nasolabial fold deepens | 颧小肌 3/10, upper-lip tooth line showing |
| M3 | 提上唇肌 | levator labii | upper lip rises, gum show | 提上唇肌 4/10, a line of upper teeth visible |
| M4 | 鼻肌·翼部 | nasalis alar | nostrils flare | right nostril flare 3/10 |
| M5 | 鼻肌·横部 | nasalis transverse | nose-bridge transverse crease | nose-bridge fine lines, restrained disgust |

### Perioral (口周区)

| ID | Term | English | Main action | Example phrasing |
|----|------|---------|-------------|------------------|
| P1 | 口轮匝肌 | orbicularis oris | purse, press, compress lips | 口轮匝肌 compresses 6/10, lip line thinning |
| P2 | 口角提肌 | levator anguli oris | mouth corner lifts | left corner 5/10, right 3/10 (asymmetric) |
| P3 | 口角降肌 | depressor anguli oris | mouth corner pulls down | 口角降肌 4/10, a pout |
| P4 | 下唇方肌 | depressor labii inferioris | lower lip pulls down | lower-lip center drop 3/10 |
| P5 | 颏肌 | mentalis | chin dimples/roughens, pressed-lip tension | 颏肌 tense 5/10, walnut-texture chin |
| P6 | 颊肌 | buccinator | cheek puffing in speech, sucking | cheeks lightly puffing mid-sentence |

### Lower & neck (下颌与颈)

| ID | Term | English | Main action | Example phrasing |
|----|------|---------|-------------|------------------|
| L1 | 下颌开合 | jaw | aperture, clench | jaw opens 15 mm, wide at sentence start |
| L2 | 咬肌 | masseter | teeth clench, jaw bulge | 咬肌 5/10, faint jaw bulge |
| L3 | 颈阔肌 | platysma | fear / shouting neck bands | 颈阔肌 4/10, fine front-of-neck lines |

### Speech stack (说话专属肌群)

Runs **in parallel** with the expression layers — opening the mouth never zeroes the
brow/eye tension.

| Element | Control points |
|---|---|
| Sentence start | does the jaw drop before phonation; lip pre-shaping (rounded / spread) |
| Mid sentence | aperture tracks the syllables; 颊肌 puffs lightly on vowels |
| Sentence end | closing style: abrupt / gradual / slightly parted with residual breath |
| Co-expressing | e.g. speaking through tears → 眶部 6/10 throughout, lip shapes follow the words but 颧肌 never fakes cheer |

**Lip-shape vocabulary** (replaces IPA): 闭唇 closed · 微启 slightly parted · 半开 half
open · 大开 wide · 扁唇咧 spread · 圆唇噘 rounded-pursed · 上齿轻咬下唇 upper teeth biting
the lower lip · 嘴角单向牵拉 one-corner pull.

### Gaze verbs & blink rate (the aliveness switch)

The gaze layer never uses adjectives — executable eye-motion and blink instructions; the
model doesn't understand mood, it understands lids and gaze lines:

| Intent | Writing |
|---|---|
| smitten / focused | gaze slowly rises to meet the lens, blinks slow (rate roughly halved), eyes brighten (lower lid faintly raised, U4 2-3) |
| shy / guilty | gaze dodges first, then sneaks back, lids half-drooped |
| sad / tired / sighing | lids low, gaze down, blinks slowing |
| nervous / flustered | blink rate up, rapid horizontal gaze sweeps |
| playful / pouty | one light blink, gaze at the lens with a smile in it |
| pensive / frozen | fixed on one point, blink intervals clearly lengthened |

### Breathing & aliveness (wax-figure antidote)

Body micro-motion visible inside the close-up frame, parallel to the expression and
**never interrupted**:

- shoulders rise faintly with breath (visible in chest-up and face close-ups)
- chest rises naturally (never "big gulping breaths" unless the plot needs it)
- loose hair stirred lightly by breath
- cheek flush extremely faint: **≤2/10** — stronger contrast instantly reads fake
- optional: one light swallow (Adam's apple / 颈阔肌 2/10)

Discipline: the breath rhythm never zeroes at emotional turns; final frames keep natural
micro-motion (breath / tremor / blink / hair).

### Common combinations (three layers → muscles)

- **True smile (Duchenne)**: M1 5-7 + U4 4-6; U5 only in high-intensity true smiles. Avoid:
  M1 10 with U4/U5 at 0 (fake smile).
- **Fake / social smile**: M1 4-5 + U4 0-2 + U5 0; optional L3: no eye squeeze. Add
  imperfection: right M1 two levels above left.
- **Sadness**: P3 4-6 + U6 upper-lid droop + M1 released to 0-1; L1 base: overall low tone.
- **Restrained anger**: U2 6-7 + U6 narrowed + P1 pressed 6 + L2 clench 4; may close the
  mouth and inhale before speaking.
- **Fear / surprise**: U1 lifted + U6 wide + P1 rounded mouth (surprise) or U5+P1 (fear
  squint).
- **Disgust**: M3 + M5 + U3 + one-sided M4.
- **Contempt**: one-sided P2 or P3 + unilateral U4 squint + gaze turned away.
- **Shyness**: gaze dodges then sneaks back + U6 half-drooped + M1 2-3 pressed down by P1
  2-3 (smile suppressed) + cheek flush ≤2. Avoid: beaming smile + deep red cheeks (both
  read as performed).
- **Smitten**: M1 3 slowly rising (corners lift bit by bit) + U4 2-3 (brightening eyes) +
  blinks slowing + gaze slowly rising to the lens. Avoid: open laughing, comic star-eyes.

### Asymmetry writing template

```
[left/right][region ID] [intensity], opposite side [intensity ± Δ], propagation delay [N] frames
```

Examples: right U2 5/10, left U2 2/10, glabella crease biased right · left M1 6/10, right M1
3/10, right side micro-lifting 4 frames late.

### FACS correspondence (optional internal check)

Use AU numbers internally to check for missing items; user-facing output uses the **Chinese
muscle names** as canonical: AU1+2→U1,U2 · AU4→U2,U3 · AU6→U4 · AU7→U5 palpebral · AU12→M1 ·
AU15→P3 · AU17→P5 · AU23/24→P1.

## Output contract

Deliver one `text` code block — the expression prompt body, directly embeddable into a video
prompt or submittable on its own — organized in blocks (merge blocks when content allows;
never create empty blocks to fill the shape). English headers shown; the Chinese 【】 headers
work identically — pick one language per prompt:

```text
[Camera & frame] 【镜头与画面】
Shot size (expression work defaults to face / chest-up close-up), angle, DOF, and how the
lighting plays on the face.

[Expression · muscle directives] 【表情·肌肉指令】
L1 base tint: <baseline muscle tone>.
L2 situational: <the main expression's muscle combination>.
L3 mask / contradiction: <muscles contradicting L2; when no mask, write "none, L1 and L2
aligned">.
Region activation: <line by line: region | direction | intensity/10 | onset-end>.
Asymmetry & imperfections: <≥3 items, sides and amplitude/delay stated>.
Breathing & aliveness: <shoulders/chest micro-rising with breath, hair stirring, cheek
flush ≤2/10; breath unbroken throughout>.

[Speech & mouth] 【说话与口部】 (with no dialogue the whole block reads: no dialogue in this
segment; the mouth keeps the L2 default tension; no exaggerated opening)
<per-clause lip shapes: aperture + lip shape + jaw; sentence-initial pre-shaping and
sentence-final closing>.

[Frame-level expression timing, total X s] 【帧级表情时序（总长 X 秒）】
0.0-X.X s: <muscle snapshot + transition verb>.
… (segments sum to the total)

[Material references] 【素材引用】 (attach per the target engine's reference syntax; delete
the whole block when unused)
<face base image: keep facial identity consistent; reference audio: lips and tone sync,
micro-expression never upstaged>.

[Negative constraints] 【负面约束】
Do not: <items contradicting this expression — e.g. symmetric standard smile, comic
oversized eyes, rubber-face whole-block deformation, no blinking, teeth fully exposed
throughout, a purely happy face contradicting L3, skin-smoothing, oily skin>.
```

Outside the block, at most two lines (never inside the code block):

- Intent mapping: user's original words "…" → decomposed into muscle and timing directives.
- Defaults disclosure (only when gaps were filled): e.g. "filled defaults: no dialogue /
  5 s / chest-up close-up".

Discipline:

- Total duration, aspect ratio, frame rate belong to the model params (CLI flags), never
  written as prompt sentences like "generate an X-second video".
- Per-second timeline segmentation works on most mainstream engines; engines preferring
  shot numbers or no timing are the engine layer's business — this block stays as is.
- Length budget: ≤1200 chars for the whole block (it is an insert, not a complete film
  prompt); when over, cut adjectives and repeated modifiers and merge region lines —
  **never cut muscle intensities, asymmetries, or timing**; dashes become commas/periods.
- Negative constraints cover only items relevant to this expression; no generic
  quality-word packs (skin-smoothing / oily skin DO belong — they directly cause plastic
  faces).
- When embedding into a larger prompt, insert the [Expression · muscle directives] [Speech &
  mouth] [Frame-level timing] blocks verbatim — never rewrite them into emotional prose;
  coordinate [Camera & frame] with the outer prompt's camera plan, subordinated to the face
  (close-up, static lock preferred — aliveness comes from the expression, not the camera;
  if a move is truly needed, slow push avoiding the emotional turn points).
- Diagnosing an existing prompt: name the concrete problems (bare emotion words, missing
  muscles, no timing, symmetrized plasticity) and their fixes; keep the user's structure
  and untouched elements.

### Worked example (ultra-rough input, no dialogue, 5 s)

User input: "就是那种社交场合尴尬又想保持礼貌的笑，别太假" — "that awkward-but-polite social
smile, don't make it fake".

```text
【镜头与画面】
Chest-up close-up, frontal tilted up 10°, shallow DOF with focus locked on both eyes,
camera locked static with no push; warm indoor key from upper left, the right cheek
keeping a soft shadow.

【表情·肌肉指令】
L1 底色 base: social wariness — 皱眉肌 baseline 2/10, 睑裂 normal, mouth corners default
flat.
L2 情境 situational: awkwardness — 颧大肌 only 3/10, 口轮匝肌 stretched 4/10.
L3 面具/矛盾 mask: polite smile — 颧大肌 tries to rise to 5/10 while 眼轮匝肌·睑部 stays
at 1/10 (no true-smile eye squeeze), a held-up smile.
分区激活 region activation: 皱眉肌 3/10 inward; 颧大肌 left 4 / right 2 lifting; 眼轮匝肌·
睑部 1/10; 口轮匝肌 4/10 stretched; 颏肌 2/10 lightly tense; gaze offset right-down 5°.
非对称与瑕疵 asymmetry: the right 颧肌 moves first, the left following ~0.12 s late; one
incomplete blink (left eye only 70% closed); right mouth corner ~15% above the left.
呼吸与生命感 aliveness: shoulders rising faintly with breath, forehead hair stirring,
unbroken throughout.

【说话与口部】
No dialogue in this segment; the mouth keeps the L2 default tension; no exaggerated
opening.

【帧级表情时序（总长 5 秒）】
0.0-1.0 s: polite gaze, slight lip press, 皱眉肌 easing 2/10 → 3/10.
1.0-2.5 s: the smile onsets — right 颧肌 snaps to 4/10, the left following late, the smile
asymmetric.
2.5-4.0 s: the smile freezes ~0.4 s, no eye squeeze, 颏肌 tight.
4.0-5.0 s: the smile recedes — 颧大肌 falling back to 2/10, returning to pressed lips;
shoulder breath-rise and hair motion continuing to the final frame.

【负面约束】
Do not: an eight-teeth standard symmetric smile, cartoon crescent eyes, an unchanged
expression across the whole segment, a purely happy face contradicting L3.
```

Intent mapping: user's original "awkward but polite smile" → decomposed into the
low-颧肌 + unrelaxed-眼轮匝肌 contradiction and per-second timing.

(A second reference shape — speaking while holding back tears, with per-clause lip shapes
and the speech stack — follows the same block structure; see the emotional-word lookup and
speech-stack sections to compose it.)

## Generation path (oxwai commands)

**Flow: pull the list → user picks the model (or takes the recommendation) → quote stage
(询价) → one confirmation round → `task --dry-run` → submit.** `<model>` below is whatever
the user chose. The compiled block is the prompt body (standalone close-up clip) or an
embedded section of a larger prompt (then only the whole is submitted).

```bash
# 1. Pull the list and let the user choose (or verify the named id's contract)
node scripts/oxwai.mjs models --type video   # video entries: taskBased, series, eco, costs
node scripts/oxwai.mjs models --json         # params contract: duration/resolution enums,
                                             # inputFiles slot, prompt cap

# 2. Quote stage (询价) — batched over the shortlist at the planned params
node scripts/oxwai.mjs estimate -m <a>,<b> -p resolution=480p -p duration=5

# 3a. Text-to-video: submit with the compiled block as the prompt
node scripts/oxwai.mjs task -m <model> \
  -p prompt="$(cat expression-block.txt)" -p resolution=480p -p duration=5 \
  -p aspect_ratio=9:16 --dry-run

# 3b. Face reference / identity lock: pass the user's face image in the entry's inputFiles
#     slot (local file → base64 data URL); the block still rides as the prompt
node scripts/oxwai.mjs task -m <model> \
  -p first_frame_url=https://.../face.jpg \
  -p prompt="$(cat expression-block.txt)" -p resolution=480p -p duration=5 --dry-run
```

Notes:

- Always `--dry-run` first — params contract, duration/resolution enums, prompt length; no
  billable call.
- The block's internal timeline must match the submitted `duration` param (segments sum to
  it); mismatch → fix the timing table before submitting.
- Video generation is async (minutes); `task` polls and downloads automatically, prints a
  `poll --task-id` resume command on timeout — the task is not lost and never billed twice.
- Draft-first economics: unless the user says otherwise or the estimate is small, first
  submission at the entry's draft resolution (e.g. 480p), then rerun at the final tier
  after validating the performance.
- On a stiff/plastic result, do not reword blindly: audit against the self-check — usually a
  missing asymmetry item, a zeroed breathing layer, an over-intense direct translation, or a
  frozen ending — fix the specific gap and regenerate.
