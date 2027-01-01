# Cinematic portrait image creation (电影感人像生图)

> **Source**: adapted for oxwai-media from the `cinematic-portrait-prompt` and `drama-female-character-design` skills (seven-segment compile, wardrobe / temperament / consistency libraries), extended with three field-tested prompt corpora — the seven-segment side-by-side method (verified on Seedream-class models), a 20-frame Jiangnan misty-rain 新中式 set, and a 20-frame European-manor tea-party set that contributes the beauty-look micro-vocabulary and the full-length proportion recipe. This file is self-contained: it takes one rough line — "a girl on a Paris street", "江南烟雨里撑伞回头" — all the way to a generated portrait through the Oxwai catalog.

## When to load this

Enter on an **explicit cinematic or stylized portrait intent** — a register keyword in the brief (电影感人像 / 胶片感 / 人像摄影大片 / 电影感写真 / 新中式人像 / 江南人像 / 洛丽塔 / 茶会 / 锁脸 / 同人连拍 / cinematic portrait / film portrait / female portrait / face lock), a reference-photo face-lock shoot, a same-person serial shoot, or refining / diagnosing a portrait prompt whose output came out stiff, fake, or "AI-plastic". A plain portrait or single-person image brief with no cinematic or stylized intent (生成人像 / 生成人物 / 画一个少女 / a woman in a café …) is **not** this skill — the generic image path already locks photorealistic photography; do not pull those briefs in here. Video face performance belongs to the micro-expression-video skill; anime combat stays with the Kling anime-combat skill; panoramic / landscape briefs where the person is a small scene element are the generic path (the chinese-colossal-image skill for 中式巨物 scenes); a brief with no human subject is not this skill.

## Interaction — flow-specific points

The oxwai-media skill's interaction protocol applies as is (collect → quote → execute). **Model choice is fully open — the methodology is engine-agnostic**: the compiled paragraph drops into any mainstream image model, and the user's pick always wins. On top of the protocol:

- **Ask round vs. auto-consent.** The image family's consent default is **on** (oxwai-media SKILL.md → The generation gate): a generation brief delivers the one prompt, states the ★ plan (cheapest-capable model · params · count · estimate) in one line, and generates in the same turn. The ask round happens only when the user asks about models / cost / options, or when they switched the image family to confirming — the round-referenced bullets below assume that case.
- **Input slot.** Face-lock mode needs an image input slot — check `inputFiles` when shortlisting (`image` on most entries).
- **Defaults.** `aspect_ratio=9:16` + 1K (a portrait brief; swap to 4:5 / 3:4 / 1:1 or a 16:9 environmental portrait in the round when the intent says so). A user's 4K / 8K passes the K-words rule (oxwai-media SKILL.md → Phase 1 · Slots): quality intent — the default reading — stays 1K with the reading disclosed in the plan line; a firm size reading is a blocking question, the tier quoted against the 1K default, never a silent plan. Photorealistic photography is both the SKILL.md default and this flow's native register — the compiled prompt opens with the photographic medium lock and closes with lens + film.
- **Prompt capacity.** A compiled prompt naturally runs 60–120 English words (≈100–220 CJK chars): the compact cinematic register sits at 60–90, the fashion / beauty register at 90–120. Target the chosen model's `params.prompt.desc` cap — compress prose, never truncate. No declared cap → compile at full length (oxwai-media SKILL.md → Important rules).
- **One prompt, one image.** The deliverable is **one prompt** in a fenced code block; exactly one image is generated per request. A serial set (N prompts, prop rotation) is compiled only when the user explicitly asks for several — each is its own quoted, gated generation.
- **Content boundaries.** Subjects are adults by default. Mature charm is written into expression, gaze, cut, light, and distance — not into exposure; the non-explicit principle of the source skills carries over. No minor-coded presentation regardless of a stated adult age.
- **Style boundary.** This flow compiles photographic portraits; an anime / illustration / 3D portrait is taken only when the user names that art style (oxwai-media SKILL.md → Phase 1 · Slots) — the segment structure survives, the medium lock switches to the named register.

## The compile method

A portrait goes "AI-plastic" for a reason that has nothing to do with resolution: **the subject, action, light, and scene have no concrete relations to each other**. Quality tags (8K / masterpiece / best quality / 超高清 / 杰作) carry zero pictorial information — they are the plastic look's typical source. The cure is one coherent natural-language paragraph in which every adjective lands on a relation: who, doing what, lit by what, surrounded by what.

Two pillars, both mandatory:

- **The seven-segment structure** decides "does the frame read as a lived moment": subject anchor × caught-mid-action × gaze & micro-expression × beauty look & wardrobe fabric × story props × micro-scene & directional light × focal length & film stock. Segments need not appear in mechanical order (scene and light often thread between action beats), but all seven must be present, with camera and film closing.
- **Temperament translation** decides "does she read as a person, not a template": an abstract temperament word (妖艳 / 御姐 / 温婉 / 清冷) is never submitted as-is — it is first translated into paintable states (brow shape, eye shape, lip color and finish, jaw tension, gaze direction, action tendency) via the lookup table below.

### Input tiers (classify before acting)

| Tier | Signs | Strategy |
|---|---|---|
| **Ultra-rough** | A phrase: "巴黎街头的女生", "雪天回眸", "a girl reading by a café window" | Pick a register + default scene genes directly, **no creative questions** |
| **Rough** | Some of: subject / mood / place / wardrobe / a reference photo | Known items first; fill the gaps from the register tables; disclose the design choices in one line outside the code block |
| **Complete** | An existing prompt or a full description | Diagnose-and-refine: validate against the seven segments and the hard rules, fix gaps and hard errors only — never rearrange the user's structure |

**Question discipline**: only decisive ambiguities, asked once in the ask round's block ⑤ (max 3): ① register / mood (default: the one the input's geography, wardrobe, or props already imply; else European cinematic); ② with a reference photo, lock the face or not (default: lock); ③ aspect ratio when the brief implies another (default 9:16). The ultra-rough tier asks none.

### The seven segments

| # | Segment | Task | Typical failure it kills |
|---|---|---|---|
| 1 | Subject anchor | A minimal neutral noun phrase for "who" | Feature stacking → the samey influencer fake face; facial words also fight the reference photo |
| 2 | Caught-mid-action | One instant in progress, ≤2 hand actions | No action → hands hanging stiff; action overload → an extra hand |
| 3 | Gaze & micro-expression | Head-turn angle + eye target + restrained expression | Bare happy / big smile → frozen toothy grin, even a distorted face |
| 4 | Beauty look & wardrobe fabric | Makeup micro-vocabulary + concrete fabrics + drape | "White sweater" → glossy textureless cloth; oversized cuts → widened shoulders |
| 5 | Story props | 1–2 memorable objects that anchor pose and gaze | Serial shoots repeat poses; in-frame text turns to gibberish |
| 6 | Micro-scene & directional light | A visible corner, light with direction + warmth + landing point | A city name → vacant background; flat white light → no layering |
| 7 | Focal length & film stock | Spatial compression + color medium | Omitted → phone-camera flatness, front-to-back equal sharpness, gray cast |

**1 · Subject anchor.** One minimal neutral noun phrase: age band + ethnicity + gender — `a young East Asian woman`, `a middle-aged French man`, `a young adult with silver hair`. At most **one** characterizing detail when distinctness is needed (silver hair, round glasses) — never a feature inventory. Facial marks are not default details; use freckles, moles, scars, or birthmarks only when the user explicitly requests them. The appearance space belongs to the reference photo; in pure text-to-image the restraint reads more natural. Core: `a young East Asian woman`.

**2 · Caught-mid-action.** Describe one instant in progress — mid-stride, turning back, tucking hair, lifting a cup, tying a scarf — in progressive tense (`caught mid-stride`, `raising her right hand lightly to…`, `turning back over her shoulder`). **Hand discipline is a hard rule: at most 2 hand actions per prompt** (a held prop counts as one); stuffing in coffee + skirt + a wave reliably spawns an extra hand. Core: `caught mid-stride, carrying a woven straw tote in her left hand while raising her right hand lightly to catch wind-tousled hair`.

**3 · Gaze & micro-expression.** Decompose emotion into a triplet: **head-turn angle** (`tilts her face gently upward` / `turning back over her shoulder` / `face angled slightly away`) + **eye target** (`looking off-frame` — strongest cinematic read / `toward the camera` / `down at the cup` / `past the viewfinder`) + **restrained expression** (`a serene, restrained poetic half-smile`, `an effortless candid smile`, `glistening eyes`, `calm poised gaze`). Restrained beats extroverted — small amplitude is also what keeps a face-lock stable. Core: `tilts her face gently upward looking off-frame with a serene, restrained poetic half-smile and glistening eyes`.

**4 · Beauty look & wardrobe fabric.** Two halves. The beauty look is a four-slot micro-vocabulary (skin finish → cheek → eyes → lips; see table below) — it replaces both the bare face and the feature inventory, and its palette must rhyme with the wardrobe palette. The wardrobe half writes concrete fabric + natural drape (`chunky cable-knit wool`, `ribbed cashmere`, `ivory silk`, `flowing cream linen`, `herringbone tweed`); only then does cloth render with texture. **Shoulder protection**: with oversized blazers or heavy knits on East Asian frames, add `delicate slim natural shoulders` to pull the shoulder line back natural — this phrase rides in nearly every frame of the source corpora. **Fabric must meet light**: `tactile knit fibers catching warm soft window side light`. Palette discipline: named palettes (`cream × crimson`, `muted olive and wheat`, `moon-white × slate-blue`), never "bright colors"; user-given colors win.

**5 · Story props.** One or two concrete objects the viewer remembers — the secret to 20 non-repeating frames of one person. Props are chosen to **anchor a gaze or an action** (film camera → peering past the viewfinder; book → lowered eyes; teacup → gently lifts the cup), not as decoration; they share the hand-action budget. In-frame text: legible words only from the user — quoted exactly with position and orientation (`a shop sign reading "Maison Bleu"` only when the user named it), one occurrence max — two or more degrade accuracy; a 细节英文信息解析点缀-style tag with no words given is template filler: render no text, disclose the reading, never author a word yourself; a lantern or fan that should be blank is written `(completely blank with no text or characters)`. Mirrors state their orientation to avoid optical contradictions.

**6 · Micro-scene & directional light.** Do not write the city — write the corner the lens can see: `Left Bank sidewalk bistro table with woven rattan chairs`, `creamy limestone storefronts`, `gilded frames and brass curiosities` of a flea market, a Jiangnan 漏窗 lattice window with bamboo shadows on white plaster. Even blurred into bokeh, concrete details give the bokeh color and structure. Light writes all three: **direction** (backlight rims her hair / window side light / `snow bounce light` / `dappled sunlight` / `soft diffused daylight`) + **warmth** (warm golden / cool luminous) + **landing point** (`rims her hair and sculpts soft warm shadows across her cheek`). The source must physically exist in the scene — window, lantern, neon, snow, table lamp; invented studio light is the still-life-flavor killer.

**7 · Focal length & film stock.** The lens decides compression, the film decides color; omit them and the frame defaults to phone-camera grayness.

| Focal length | Habitual aperture | Effect | Use |
|---|---|---|---|
| 35mm | f/2–f/2.8 | environmental narrative, figure woven into scene | street, environmental portrait |
| 50mm | f/1.4 | near-eye natural view, mild compression | daily documentary, window / table scenes |
| 85mm | f/1.4–f/1.8 | classic portrait compression + creamy bokeh | close-ups, half body, 回眸 |
| 135mm | f/1.8–f/2 | strong compression, background into color blocks | distant candid, theatrical |

| Film stock | Color bias | Matches |
|---|---|---|
| Kodak Portra 400 | warm skin tones, creamy highlights, fine grain | universal first choice |
| Kodak Gold 200 | warm gold, everyday life | golden-afternoon streets |
| Fuji Pro 400H | cool, airy, green-leaning | mist, rain, snow, greenery |
| Cinestill 800T | tungsten balance, neon halation | night, lantern / neon scenes |

Grain words: `fine organic grain` (subtle) / `rich organic grain` (retro). Write the **bokeh's content**, not just "bokeh": `creamy shallow-depth optical bokeh softly melting the distant limestone buildings into smooth airy tones`. Rule: pick the scene's light first, then the film — 暖金阳光 → Portra 400 / Gold 200; 清冷雪景 → Fuji Pro 400H; 霓虹夜景 → Cinestill 800T. Environment-heavy frames lean 35–50mm; subject-dominant frames lean 85–135mm.

### Beauty-look micro-vocabulary (segment 4, first half)

Four slots, one entry each, finishes named (matte / satin / gloss / shimmer); colors rhyme with the wardrobe palette.

| Slot | Vocabulary |
|---|---|
| Skin finish | `natural skin with visible pores` · `soft matte complexion with faint under-eye texture` · `fine natural skin texture with a clean even tone` · `authentic subtle skin texture` (minimum baseline, not a license to smooth) |
| Cheek | `peachy-apricot cheek flush` · `strawberry-milk blush swept high under the eyes` · `rosy winter cheeks` |
| Eyes | `soft apricot-peach matte eyeshadow` · `warm light-brown matte shadow` · `soft tea-brown gradient shadow` · `lilac-shimmer eyeshadow` · `soft brown tightliner` · `subtle lower-lid shimmer / natural lower-lid definition` |
| Lashes | `delicate lower lashes` · `wispy curled lashes` · `crisp separated lashes` · `naturally curled lashes` |
| Lips | `dusty-rose satin lips` · `creamy rose-nude satin lips` · `peach-jelly glossy lips` · `glossy sakura-pink lips` · `nude-pink gloss lips` · `rosewood satin lips` · `vintage rosewood satin lips` |

The clean-face realism default is: `visible pores, faint under-eye texture, fine natural texture, clean even skin tone, minimal makeup, no beauty smoothing`. Unless the user explicitly requests facial marks, do not add moles, scars, freckles, dark spots, birthmarks, or other discrete markings. Beauty words must never drift into skin smoothing; the plastic face is the failure this vocabulary exists to prevent.

### Full-length & proportion control

When the frame is full-body, add the proportion recipe before the lens clause: `full-length slightly low waist-level shot capturing natural tall slender proportions, balanced 7.5-head body ratio with naturally long slender calves and proper anatomical knee-to-ankle length, clear floor space below her shoes` — it prevents stretched shins, foreshortened knees, and floating feet, and demands real floor so the figure is grounded. **Crop-line rule**: never crop at a joint (fingers, wrist, knee, ankle) — show the shoes by going full-length. Long-leg elegance comes from high-waist cuts and stance, never from proportion distortion or wide-angle exaggeration.

### Cinematic enhancement laws (stack on the seven)

1. **Unified emotion.** Pick one concrete emotion first — wistfulness, restrained joy, longing, calm certainty; head-turn direction, light warmth, weather, and grade all serve it. "Pretty" is not an emotion; neutral is the failure state.
2. **Real-scene sources.** The key light must exist in the scene — window, lantern, neon, snow bounce, table lamp; warm practical light keys the face, cold light rims or haloes behind.
3. **Touch-point details.** One or two micro-interactions between body and world — `delicate snowflakes resting on her lashes and cream wool scarf`, steam over a teacup rim, wind lifting hair strands, tiny golden osmanthus blossoms resting on her dark hair and shoulder. The touch point is the evidence that this moment existed.
4. **Three-layer depth** (optional, advanced): foreground blur (flower branch, glass, rain-beaded window) → subject → background bokeh; scene lights stay in the background as soft orbs.
5. **Skin authenticity.** Write evidence, not a slogan: `visible pores`, `faint under-eye texture`, `fine natural texture`, `soft natural highlights`, `slight facial asymmetry`, `no beauty smoothing`. Keep the complexion clean and even; do not turn realism into a defect list.
6. **Air** (matched to emotion): thin mist, floating dust (`subtle dust motes` in a lattice-window beam), fine rain, halation — atmosphere builds spatial layering.

### Realism pass (mandatory for photographic portraits)

After the seven segments compile, run the prompt through a realism pass. The target is "a photograph that happened", not "a beauty campaign": imperfect evidence — skin, hair, cloth, light, and timing — is what separates cinema realism from a polished ad render.

**Register.** For realism-critical portraits, open with a candid documentary frame before the seven-segment body: `Photorealistic candid editorial photograph, shot on a full-frame camera, 85mm lens at f/2, documentary framing.` Use `cinematic` for mood or grading, not as a substitute for a lived moment.

**Evidence stack.** Add only as much imperfection as the frame needs — usually two to four phrases across these layers:

| Layer | Concrete evidence |
|---|---|
| Skin | `visible pores`, `faint under-eye texture`, `fine natural texture`, `soft natural highlights`, `slight facial asymmetry` |
| Hair | `stray strands`, `flyaways`, `wind-loosened hair`, `hair caught on a collar` |
| Wardrobe | `fabric weave`, `pressure creases at the elbow`, `natural wrinkles near the buttons`, `slight shoulder asymmetry` |
| Pose | `caught mid-stride`, `weight shifted`, `jaw relaxed`, `not posing`, `glancing briefly past the camera` |
| Light | `mixed cold and warm practical light`, `specular catch on skin or metal`, `subtle lens falloff`, `fine organic grain` |

**Ad-speak ban.** Avoid `flawless`, `porcelain`, `doll-like`, `perfect skin`, `luxury beauty`, `studio glamour`, and similar campaign wording. `elegant`, `high-end`, or `couture` may describe wardrobe or mood, but never replace the realism evidence. Use `no beauty smoothing` at most once; do not pile negative instructions.

**Clean-face default.** Real skin needs texture, not facial props. `visible pores`, `fine natural texture`, and a clean even complexion are enough for realism. Do not request moles, scars, freckles, dark spots, or birthmarks unless the user asks for that exact identifying feature; if requested, state it once and keep it subtle and consistently placed in a series.

**Failure escalation.** If the result still reads plastic or wax-like, diagnose in this order: remove ad-glamour vocabulary → add mixed directional light and hair/cloth imperfection → switch from a fast eco tier to a photo-grade non-eco model. A model change is a new quoted, gated plan.

### Face-lock mode (reference photo)

When the user supplies a frontal reference and wants the same face, the lock sentence opens the prompt — `Keep the same young East Asian woman's face and natural features from the reference photo.` — with its subject matching the reference (gender, age band, ethnicity). The body then contains **zero facial-feature words** (they fight the reference and break the lock); emotion travels only through the segment-3 micro-expression (small amplitude, bone structure untouched). The reference rides the entry's `inputFiles` slot (local file → base64 data URL).

### Serial shoots (prop rotation)

Same person, same style, N frames: **fixed** — subject anchor, hairstyle, wardrobe palette, render register (and the face-lock sentence when a reference exists); **rotating** — prop × caught-mid-action × scene corner × light moment; every frame changes at least the prop and the action. Rotation examples: film camera + peering past the viewfinder + flea market + dappled sun → straw tote + tucking hair mid-stride + limestone street + golden backlight → espresso cup + lifting the cup + Left Bank bistro table + window side light → oil-paper umbrella + catching raindrops + wet bluestone lane + diffused overcast. Deliver N prompts only on explicit request, each with a one-line prop / action / scene summary for picking, each its own gated generation.

**Identity anchors for series without a reference photo**: fix bone-structure wording, hairstyle structure, palette ratio, and one repeated motif in two or three positions (scarf knot ↔ hair ribbon ↔ sock trim) — the viewer recognizes her across frames by silhouette + palette + repeated motif, not by feature restatements. Add a facial identifying mark only when the user explicitly requests it.

### Registers (scene × wardrobe × prop × light lookup)

Pick one register per prompt (cross-borrowing single items is fine); the register fixes the scene anchors, wardrobe family, props, and the light–film pairing. Specialized terms stay in Chinese characters inside English prose — models read 马面裙 / 油纸伞 / 盘扣 natively and stably.

**European cinematic** (default when nothing points elsewhere): scenes — sunlit Paris limestone street, Left Bank sidewalk bistro table with woven rattan chairs, antique flea market of gilded frames and brass curiosities, stone balustrade of a river bridge, dew-beaded window glass. Wardrobe — `flowing cream linen dress`, `olive linen blouse`, `chunky cable-knit wool sweater` + `crimson cashmere scarf`, `herringbone tweed`, `camel overcoat`, `trench coat`. Props — vintage 35mm film camera, woven straw tote, espresso cup + golden croissant, clear bubble umbrella, loose ranunculus bouquet, worn paperback, vintage bicycle with wicker basket, sparkler (night). Light + film — golden afternoon backlight → Gold 200 / Portra 400; window side light → Portra 400; bridge dusk → Portra 400; neon night → Cinestill 800T.

**Jiangnan mist / 新中式**: scenes — arched stone bridge veiled in luminous morning mist; the bow of a dark-canopied 乌篷船 gliding in gentle rain; a narrow alley of 粉墙黛瓦 whitewashed plaster and dark slate roofs; an octagonal 漏窗 lattice window casting bamboo-leaf shadows; a Suzhou garden corridor of dark wood pillars; a carved wooden teahouse window over the canal; lotus ponds; stone steps descending to water; an osmanthus courtyard at early autumn; blue-hour lantern light on wet slate rooftops. Wardrobe — `pale moon-white silk mandarin-collar blouse with 盘扣 frog buttons`, `pale celadon silk modern qipao`, `ivory jacquard modern Chinese blouse`, `Song-style sheer silk robe over a cream inner top` (宋制), `high-waisted flowing 马面裙 mamian skirt`, `cream quilted silk short jacket`, `muted dusty-rose cotton-linen blouse` — `delicate slim natural shoulders` rides in every one. Props — 油纸伞 oil-paper umbrella (plain translucent ivory), 团扇 round silk fan with a painted bamboo motif, blank silk lantern `(completely blank with no text or characters)`, thread-bound antique book, calligraphy brush + inkstone, woven bamboo basket of lotus pods, celadon teacup with rising steam, koi at stone-step water. Light + film — misty dawn / overcast rain → Fuji Pro 400H (`luminous overcast mist light`, `soft luminous sky light bouncing off the white wall`); warm neutral interiors → Portra 400; blue hour + lantern → Cinestill 800T (`warm lantern glow against deep indigo twilight`); bamboo golden-green shafts → Gold 200.

**Verified user default: modern lavender golden-hour** (confirmed 2026-12-29; applies when the user asks for their default portrait style and does not name another register): a 24-year-old adult East Asian woman in a close-up whose default gaze rests on the camera with quiet warmth; dark hair strands lifted by a soft breeze; a lavender silk slip dress plus a cream lightweight cashmere cardigan slipped over one shoulder; a small sprig of fresh lavender near the collar; rows of lavender melting into creamy violet-green bokeh with one blurred stem crossing the foreground; low golden-hour backlight from the upper right rimming hair and shoulder, with soft sky-reflected fill on the face and collarbone; 85mm f/1.4, Portra 400, fine organic grain. Keep `visible pores`, `faint under-eye texture`, `fine natural texture`, `clean even complexion`, and `no beauty smoothing`; do not add facial marks unless explicitly requested — this register's appeal is tactile realism inside romantic light, not campaign gloss. For other subjects, transfer the pattern rather than the literal flowers: warm rim light + soft fill, two-material modern wardrobe, a small eye catchlight with camera-directed gaze as the default, one foreground occluder, and one dominant floral/color field. The confirmed execution plan was `gpt-image-2.6-sunburst-eco` at 9:16 / 1K / one image, chosen over the fastest eco tier for close-up eye and skin detail; recheck the live catalog and quote before reuse.

**Default-gaze variation for this style.** Camera-directed eye contact is the style anchor, but do not render every image as a rigid frontal portrait unless the user explicitly asks for that. For a single image, randomly choose one coherent variant: roughly 75% direct lens contact; 15% eyes just past the lens with a 10–20° face turn; 10% gaze passing off-frame while the head stays within 25° of camera. Pair any variant with a small random head tilt or chin height change (`level`, `slightly raised`, `slightly lowered`, `3–8° tilt`) and keep the same quiet warmth, catchlight, rim/fill light, wardrobe palette, foreground occluder, and dominant color field. Explicit camera-gaze wording wins; explicit away-gaze wording also wins and is a deliberate exception, not a replacement of the default style.

**European-manor tea-party / Lolita fashion**: scenes — timber rose arbor in blush and ivory blossom; sunlit glass conservatory of potted hydrangeas; carved white-stone fountain turning spray into golden rim glow; lace-draped lawn tea table with a silver three-tier dessert stand; cascading pale-lavender wisteria pergola; white-painted bay window seat; vintage cream-and-gold garden carousel; tall arched French windows striping the floor with light; citrus trees inside the conservatory; a white-and-gold grand piano with fresh roses on the lid; balcony table at golden-hour candle-lighting. Wardrobe (the Lolita system — adult styling, terms verbatim): `cream French-rose cotton-sateen OP`, `dusty-blue cotton-sateen JSK layered with an ivory French-embroidered lace apron over a white chiffon ruffled blouse`, `Peter Pan collar`, `ruched puff sleeves` / `hime sleeves`, `ivory jacquard over-knee socks`, `caramel-brown vintage Mary Janes` / `blush bow tea-party shoes`, `braided lace straw bonnet` / `KC headband`, `pearl strand choker` / `pearl teardrop earrings`, `hand-crocheted cream lace shawl`, `white lace gloves`. Props — ivory scalloped-lace parasol, gilded floral porcelain teapot, engraved silver tea bell, half-open ivory wood-ribbed lace folding fan, rose macaron, round white-lace handbag, unfinished watercolor rose study on a wooden easel, fluffy white long-haired cat with a pink ribbon bell. Light + film — warm spring afternoon / golden hour → Portra 400 (`warm golden late-afternoon backlight rims her hair`); overcast pastel garden → Fuji Pro 400H; billowing sheer curtains backlit → Portra 400; dusk candles → Cinestill 800T.

### Temperament translation (eighteen)

Main temperament owns the face; secondary temperaments (max two) go to action and wardrobe language only. Smiling differences live in eyelid + mouth-corner amplitude; anger lives in brow-space and jaw tension — never in a viewpoint change.

| Temperament | Static face & makeup | Main expression | Action tendency |
|---|---|---|---|
| 清纯 pure | soft brow arch, clear bright eyes, light rose lips | mouth corners barely lifting, eyelids at rest | tidying a sleeve, holding a book |
| 成年甜美 adult sweet | rounded soft facial lines, light peach makeup | smile opening on recognition | slight head tilt, small reach |
| 温柔温婉 gentle | adult bone structure, natural lip color | steady soft gaze, stable smile | folded hands, slow open palm |
| 御姐 queen | defined jawline, elongated eye shape | chin slightly raised, level direct gaze | hand at waist, open palm |
| 冷艳 cold-aloof | straight or lightly arched brows, restrained lip color | lips closed, steady gaze | still stance, hand near the hilt |
| 妖艳 / 妩媚 seductive | elongated eye tails or softly curved brows, glossy refined lip makeup | side glance, one-sided mouth-corner lift / narrowed-eye light smile | loose wrist, side-body backward glance, hand near cheek |
| 狡黠 sly | one brow lightly raised | looking first, corners following | one hand hidden, toying with the signature object |
| 威严 commanding | stable brow shape, crisp contours | slight downward gaze, level lips | planted feet, opened shoulders |
| 英气 dashing | clear brows and eyes, low-makeup | target-locked gaze, lips lightly pressed | natural readiness |
| 干练 capable | focused gaze, stable jaw | crisp gestures | adjusting a cuff, definite hold |
| 火爆 fiery | sharp brows, vivid lip color | raised-brow admonishing, direct gaze | hands on hips, two-finger signal |
| 暗黑 dark | deep lip and eye tones, cold shadows | appraising, restrained smirk | few movements, long pauses |
| 慵懒 languid | relaxed neck and shoulders, soft eyelids | half-lowered lids, faint smile | leaning stance with explicit support |
| 俏皮 playful | lively brows and eyes | smile rising first, eyes curving after | fixing a hair ornament, head tilt |
| 疏离 detached | clean makeup | gaze passing above the viewer | hands falling naturally |
| 伤感 wistful | brow-center lightly drawn, lower lids slightly tight | mouth corners a touch down | hands holding an old object |
| 坚韧 resilient | firm gaze | lip line steadied | weight-bearing foot planted |
| 成熟妩媚 mature charm | open brows and eyes, lingering gaze | small mouth-corner lift | side-body waist-hip line, steady gaze |

### Micro-expression library (segment 3 quick picks)

含笑直视 gaze resting on the lens, mouth corners barely lifted, eyelids relaxed · 侧目试探 face stays side-on, only the eyes come back first · 单侧浅笑 one corner slightly higher, brow tip light · 低头抬眼 chin naturally in, eyes up at the lens · 回眸认人 eyes turn before the head, shoulders keep their direction · 慵懒凝视 loose neck and shoulders, upper lids a little low · 专注凝神 lips pressed, gaze inward, brow-center faintly drawn · 羞涩 gaze briefly down, corners lightly gathered, natural neck and shoulders.

### Pose physics & hand discipline

Every pose needs a physical basis — weight, support, hand position; a pose without physics floats. Weight-bearing leg planted; leaning poses name the support (wall, railing, chair edge, swing ropes); seated poses name the seat edge and foot contact (`seated on the front edge, feet supporting, knees naturally together to one side`); crouches balance through the balls of the feet (`crouching gracefully on weathered stone steps`). One main action + at most one auxiliary action per frame; a held prop occupies a hand. Fingers fully in frame, grips with visible support — extra or merged fingers are the highest-frequency failure, and the closing sentence of a complex-grip prompt should say so (`complete fingers, natural grip`). One wind direction per frame for hair, hems, ribbons; still frames default to a light breeze.

### Age as an independent dimension

Age is stated, not implied — a "58-year-old executive" never gets a 30-year-old default face. Age lands on facial soft tissue, skin finish, hairline, neck and hands — not on posture or wardrobe assumptions (age does not auto-mean gray hair, a stoop, or plain clothes). Six-point consistency within a frame / series: face, eye area, neck, hands, hair, figure must read the same age. Adult bands: 18–22 clear adult faces, natural fullness · 23–27 defined adult bone structure, avoid over-smoothing · 28–32 mature contours with natural skin, faint expression lines allowed · 33–47 individualized soft-tissue contours, restrained eye-area texture, no tired-face default · 48–68 defined mature features, natural fine lines and volume shifts, sparkle kept.

### Failure diagnosis

| Symptom | Cause | Precise fix |
|---|---|---|
| Stiff figure, hands hanging | no action segment | write one caught-mid-action instant |
| Extra hand / merged fingers | hand-action overload | cut to ≤2 hand actions; add `complete fingers, natural grip` |
| Frozen toothy grin, warped face | bare happy / big smile / beautiful | decompose into head turn + eye target + restrained micro-expression |
| Samey fake influencer face | feature stacking in the anchor | reduce to the minimal noun phrase; distinctness via one detail |
| Face lock fails | facial words fighting the reference | lock sentence first; zero feature words in the body |
| Smooth glossy textureless cloth | generic garment words | name the fabric, its drape, and its light relation |
| Widened bulky shoulders | oversized cut on an East Asian frame | add `delicate slim natural shoulders` |
| Serial frames repeat poses | nothing rotates | rotate prop × action × scene corner × light moment |
| Gibberish in-frame text | unquoted / over-numerous text | exact quoted words + orientation, one occurrence; or write "blank" |
| Mirror contradictions | unspecified mirror logic | state what the mirror reflects and its orientation |
| Vacant background | city-name-only scene | write the visible corner's concrete objects |
| Flat gray phone-camera look | missing segment 7 | add focal length + film stock + grain; write the bokeh's content |
| Plastic / wax skin / campaign-ad gloss | studio-glamour wording, generic skin baseline, or an eco fast tier smoothing the frame | run the realism pass: candid documentary framing, mixed directional light, visible pores + faint under-eye texture + fine natural texture, stray hair, pressure creases; if it persists, switch to a photo-grade non-eco model and re-quote/gate |
| Dirty-looking face from random moles / scars / spots | `blemish`, `mole`, `scar`, or similar wording interpreted as required facial props | remove those nouns; use `visible pores`, `faint under-eye texture`, `fine natural texture`, and `clean even complexion`; explicitly exclude discrete facial marks unless the user requested one |
| Stretched legs, floating feet | full-length without proportion control | the proportion recipe + floor space + crop-line rule |
| Two emotions fighting | no unified emotion | pick one concrete emotion; let stance, light, weather, grade serve it |

### Pre-delivery self-check

- [ ] All seven segments present — anchor / action / gaze & micro-expression / beauty & fabric / prop / scene & light / lens & film?
- [ ] Anchor is a minimal noun phrase, no feature inventory; with a reference, the lock sentence is first and the body has zero facial words?
- [ ] Hand actions ≤2 (props counted)? Fingers and grips explicit on complex holds?
- [ ] Emotion decomposed into head turn + eye target + restrained expression — no bare happy / big smile / beautiful?
- [ ] Fabric concrete with drape; shoulder protection present on oversized / heavy-knit frames; fabric meets light; named palette; 2–3 main materials max?
- [ ] Props 1–2, anchoring a gaze or action; in-frame text only user-worded — exact, quoted, ≤1 occurrence, never agent-authored?
- [ ] Scene is a visible corner, not a place name; light has direction + warmth + landing point from a real in-scene source?
- [ ] Focal length + film stock close the prompt and match the scene's light; bokeh content written?
- [ ] Unified emotion holds; at least one touch-point detail; skin authenticity stated?
- [ ] Realism pass applied for photographic portraits — candid register, 2–4 skin / hair / cloth evidence details, mixed light, no ad-speak or smoothing?
- [ ] Full-length frames carry the proportion recipe and respect the crop-line rule?
- [ ] No quality tags (8K / masterpiece / best quality / 超高清) anywhere?
- [ ] One self-sufficient paragraph in a code block, in the user's language; Chinese terms (马面裙 / 油纸伞 / 团扇 …) kept as characters in both language versions?

## Worked examples (granularity demos, not sentence templates)

### Example 1 | 乌篷听雨 (Jiangnan register · 85mm · Fuji Pro 400H · 9:16)

```
Photorealistic cinematic film portrait in gentle rain: seated gracefully near the bow of a traditional dark-canopied 乌篷船 gliding through a Jiangnan water town, a young East Asian woman with delicate slim natural shoulders wears a pale celadon silk modern qipao, holding the bamboo handle of a plain translucent ivory 油纸伞 oil-paper umbrella tilted lightly over her shoulder with one hand while her other hand rests calmly in her lap, gazing peacefully at rain ripples on the emerald canal with a serene, restrained half-smile, fine raindrops shimmering against the misty whitewashed 粉墙黛瓦 rooftops behind her, luminous overcast mist light wrapping her face, authentic subtle skin texture, clean balanced natural skin tones, shot on an 85mm f/1.4 lens on Fuji Pro 400H film with fine organic grain.
```

### Example 2 | 玫瑰花廊 (tea-party register · full-length proportion recipe · 85mm · 9:16)

```
Photorealistic film portrait under a timber rose arbor blooming with blush and ivory blossoms outside a vintage garden villa, warm spring afternoon sunlight filtering through leaves onto her hem: a full-length slightly low waist-level shot capturing natural tall slender proportions, balanced 7.5-head body ratio with naturally long slender calves and proper anatomical knee-to-ankle length, clear floor space below her shoes. A young East Asian woman with delicate slim natural shoulders rests an open ivory scalloped-lace parasol against her shoulder while lifting one skirt corner with the other hand and a gentle smile, looking brightly toward the lens; wearing luminous warm-porcelain skin with authentic subtle texture, soft apricot-peach matte eyeshadow, delicate lower lashes, and dusty-rose satin lips; dressed in a cream French-rose cotton-sateen high-waist OP with a square lace collar and ruched puff sleeves, ivory jacquard over-knee socks, and caramel-brown vintage Mary Janes, styled with a braided lace straw bonnet and a pearl strand choker; tactile cotton-sateen weave catching the warm side light, shot on an 85mm f/1.4 lens on Kodak Portra 400 film with fine organic grain.
```

### Example 3 | CBD dusk candid (modern urban · realism pass · 85mm · 9:16)

```
Photorealistic candid editorial photograph, shot on a full-frame camera, 85mm lens at f/2, documentary framing. A young East Asian adult woman in a dark charcoal tailored wool suit and ivory silk shirt walks through a modern CBD lobby at dusk. Caught mid-stride, she holds a charcoal cashmere coat over her forearm and glances briefly past the camera with calm authority, jaw relaxed, lips lightly pressed, not posing. Her skin has visible pores, faint under-eye texture, fine natural texture, a clean even complexion, and no beauty smoothing; a few stray strands of black hair are loosened by wind. The wool suit shows real fabric weave, pressure creases at the elbow, and slight shoulder asymmetry, while the silk shirt has natural wrinkles near the buttons; a steel watch catches mixed light. Cold blue dusk enters through floor-to-ceiling glass, and warm amber lobby lamps light one side of her face; marble floor and distant glass doors blur into real reflections. Kodak Portra 400 tones, fine organic grain, subtle lens falloff, slightly imperfect candid timing.
```

(In a Chinese conversation each example is written in Chinese — same information, the same canonical terms; one prompt, one code block.)

## Generation path (via the oxwai-media skill)

**Flow: collect (oxwai-media SKILL.md → Phase 1) → quote → `gen --dry-run` → generate — one prompt, one image, under the image family's consent default (on) with the ★ plan stated in one line; the ask round happens only when the user asks about models / cost / options or switched the image family to confirming.** `<model>` below is whatever the user chose (the ★ cheapest-capable pick by default); shortlist ids are placeholders — take candidates from the live list each time, never from this example.

```bash
# 1. Quick list for the image shortlist (read contracts per the oxwai-media skill (Phase 1))
node <oxwai>/oxwai.mjs models --type image,image_tool   # image entries + image-processing tools, with cost ranges

# 2. Quote — batched over the shortlist at the planned params
node <oxwai>/oxwai.mjs estimate -m <a>,<b>,<c> -p aspect_ratio=9:16 -p resolution=1K

# 3a. Text-to-image — submit the compiled portrait paragraph in the user's language.
#     One call, one image — the single prompt:
node <oxwai>/oxwai.mjs gen -m <model> \
  -p prompt="$(cat portrait.txt)" -p aspect_ratio=9:16 -p resolution=1K --dry-run
node <oxwai>/oxwai.mjs gen -m <model> \
  -p prompt="$(cat portrait.txt)" -p aspect_ratio=9:16 -p resolution=1K

# 3b. Face-lock entry: pass the reference photo in the entry's inputFiles slot
#     (local file → base64 data URL — oxwai-media SKILL.md → Phase 3; the tr -d form works on both BSD and GNU base64);
#     the lock sentence is the prompt's first clause, the body carries zero facial words
IMG_URL="data:image/jpeg;base64,$(base64 < ref.jpg | tr -d '\n')"
node <oxwai>/oxwai.mjs gen -m <model> \
  -p image="$IMG_URL" \
  -p prompt="Keep the same young East Asian woman's face and natural features from the reference photo. …" \
  -p aspect_ratio=9:16 -p resolution=1K --dry-run
```

Notes:

- `<oxwai>` = the oxwai-media skill's scripts directory — load that skill for runner detection (node / python / sh) and the full command semantics.
- `--dry-run` first, and the command by `taskBased` (`gen` for sync entries, `task` for task-based ones) — oxwai-media SKILL.md → Phase 3.
- Prompt length: stay within the chosen entry's advertised cap — compress prose, never truncate. Quotes inside the prompt: pass via `--params-json '{"prompt": "…", "aspect_ratio": "9:16"}'` when shell quoting gets hairy.
- Exactly one image per request. A serial set compiles N prompts and runs N single-output calls, one after another, each quoted and gated up front as one plan. If the portrait drifts (plastic face / stiff stance / warped smile), diagnose via the failure table, fix the prompt, regenerate — a regeneration is a new paid call and passes the generation gate too. For plastic / campaign-ad gloss, run the realism pass first; an eco fast tier may bias toward smoothing, so disclose that trade-off when it is selected.
- The aspect ratio is the slot value — 9:16 unless the user set one in the round.
- Post-processing a delivered image — 去背景 / 擦除 / 高清放大 — resolves the tool entry live from the step-1 pull (`--type image,image_tool` includes the `?type=image_tool&client=agent` entries; the full recipe is in the oxwai-media skill's references/models.md): **去背景 → `remove-background`** (`scene`: general / human / product), **擦除 → `erase-image`** (`scene`: `selected_area_erase` + `area` normalized coords or `maskUrl` mask / `full_screen_text_erase`), 高清放大 → `upscale-image`. Each is its own quoted paid call (`gen` — `taskBased` per entry; the image goes in the entry's `inputFiles` slot as a **public https URL** — tool models reject a base64 data URL with HTTP 400, unlike generation models, so a local file must be hosted at a URL first), under the image family's consent default and only when the user asks for that processing.
