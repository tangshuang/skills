# Chinese colossal-aesthetic image creation (中式巨物生图)

> **Source**: adapted for oxwai-media from the `chinese-colossal-image-prompt` skill (wonder patterns / form vocabulary / scale evidence, three reference files). This file is self-contained: it takes one rough line — "a cloud-borne celestial palace" — all the way to generated images through the Oxwai catalog.

## When to load this

Enter (triggers in this skill's SKILL.md description) for a **Chinese colossal-aesthetic still image** — or to refine/diagnose a prompt for one — whether or not a model is named. Poetry input (a classical Chinese verse to turn into a scene) and reference-image input (translate a reference into the Chinese colossal style) enter the same skill. If the input has no Chinese element and no Chinese-direction intent, put a one-line route check in the ask round (block ⑤) — don't fabricate a Chinese reading.

## Interaction — flow-specific points

The oxwai-media skill's interaction protocol applies as is (collect → quote → execute). **Model choice is fully open — the methodology is engine-agnostic**: any image model can render it, and the user's pick always wins. On top of the protocol:

- **Ask round vs. auto-consent.** The image family's consent default is **on** (oxwai-media SKILL.md → The generation gate): a generation brief delivers the one prompt, states the ★ plan (cheapest-capable model · params · count · estimate) in one line, and generates in the same turn. The ask round happens only when the user asks about models / cost / options, or when they switched the image family to confirming — the round-referenced bullets below assume that case.

- **Input slot.** Reference-image input needs an image input slot — check `inputFiles` when shortlisting (`image` on most entries, `image_urls` on minimax-h3-image).
- **Prompt capacity.** The methodology's medium is a long paragraph (a compiled prompt naturally runs 250-350 CJK chars or 400-600 EN words). Target the chosen model's `params.prompt.desc` cap — e.g. seedream's ≤300 CJK / 600 EN words — compress prose, never truncate. No declared cap → compile at full length (oxwai-media SKILL.md → Important rules). A smaller catalog cap is a mismatch worth one line in the round (hard compression to a sparse sketch, or a roomier model).
- **One prompt, one image.** The deliverable is **one prompt**, and **exactly one image is generated per request** from it (oxwai-media SKILL.md → One output per request). Quote that single image in block ①.
- **Style.** The oxwai-media skill's default applies, and the Render register below says the same: photorealistic photography, locked into the prompt's first clause (「写实摄影，实拍」 / "Photorealistic photograph, shot on …"). The aesthetic routes below choose content, not render style; a non-photographic route (blueprint, concept art) is taken only when the user explicitly asks for it.
- **Prompt output.** One self-sufficient paragraph, in a fenced code block the user can copy verbatim, in the user's language. Variants — other densities, other cameras, a translation — only when the user explicitly asks for them.
- **Ratio and resolution.** `aspect_ratio=9:16` + 1K unless the user names another tier — and a named 4K / 8K first passes the K-words rule (oxwai-media SKILL.md → Phase 1 · Slots): quality intent (the default reading) stays 1K with the reading disclosed; a firm size reading is a blocking question, the K-tier quoted against the 1K default, never a silent plan. The one prompt is composed to fit that single ratio — never a prompt per ratio, never a ratio switch on your own. Block ② shows both so the user can swap them.
- **Contract.** The ratio param is `aspect_ratio` on seedream / qwen / wan / z-image. Image models are mostly sync `gen` (minimax-h3-image is task-based → `task`) — the `taskBased` field is authoritative.

## The compile method

A rough line like "a grand ancient Chinese heavenly palace, super huge, 8K, stunning fairyland" usually earns three kinds of waste from the model: a **desktop miniature** (no scale reference), a **cyber nightclub** (neon everywhere), a **European pastiche** (Gothic spires + glass curtain walls). The fault is not the model's: abstract adjectives were given instead of the two things that matter — **authentic architectural nomenclature** (locks the Chinese bone structure) and **scale evidence** (lets the brain read "colossal").

Two pillars, both mandatory:

- **The impossible relation** decides "wonder or just a big building": one subject-verb sentence readable in a second ("three celestial rivers flow upward, bearing a palace city") replaces piles of adjectives. Wonder = a clear impossible relation × a visible scale-evidence chain × restraint in framing and negative space.
- **The scale-evidence chain** decides "colossus or bonsai": translate "huge" into renderable physical facts — multi-level references, far-field same-depth anchors, off-frame extension, atmospheric layering. Without the chain, a palace filling the whole frame is still a ten-meter rockery.

### Input tiers (classify before acting)

| Tier | Signs | Strategy |
|---|---|---|
| **Ultra-rough** | A phrase: "Chinese colossus", "a cloud-borne celestial palace", "White-Jade Capital" | Pick a wonder archetype directly, default scene genes, **no creative questions** |
| **Rough** | Some of: subject / mood / elements / a poem / a reference description | Archetype as skeleton; user's elements replace the matching modules; fill gaps with creative defaults |
| **Complete** | An existing prompt or full scene description | Treat as diagnose-and-refine: validate against the hard rules (impossible relation / scale chain / purity gates), fix gaps and hard errors only — never rearrange the user's structure |

**Question discipline**: only decisive ambiguities, asked once in the ask round's block ⑤, max 3 plain questions — ① how to handle figures (default: a robed figure seen from behind as the scale anchor); ② aesthetic route (default: xianxia epic, photographed as real; alternatives: historical realism — also photographic — or blueprint-develop, non-photographic, only when the user asks); ③ density (default: balanced — the three-tier set only when the user asks for variants). The ultra-rough tier asks none of these.

### Five-step compile

1. **Classify input + route.** Reference-image input: extract only camera, framing, visual flow, element typology; translate non-Chinese elements via the conversion table below; do not replicate the original subject. Poetry input: the "four extractions" — noun of building element → subject; verb-spatial relation → camera; quantity/scale word → colossus intensity; time/weather word → lighting.
2. **Write the wonder subject-verb sentence.** Pick from the twelve archetypes (below) or compose by syntax; it must read in one second. If you cannot write the sentence, it is not yet a wonder — redesign.
3. **Fill the seven scene genes** (internal, never output): ① element subject (form-vocabulary granularity) ② camera & framing (three-distances selection) ③ lighting & color family ④ scale anchor (figure or substitute) ⑤ worldview anomaly (at least one) ⑥ one finishing detail ⑦ density tier.
4. **Attach scale evidence.** A far-field colossus must pass a monumental operator (云霞锁腰 / proportion chain / 形势分层); mid/near field switches to ambience operators (光尘可见 / 静中一动 / 灵气微光); reference depth, frame occupancy, and focal length per the scale-evidence rules.
5. **Output one prompt** in a code block; pass the three purity gates and the self-check.

### Output contract

- **Default: one prompt** — one self-sufficient paragraph: balanced density, the one distance the subject calls for (三远法 below), written for the slot's aspect ratio. Exactly one image is generated from it per request. The user may name density, camera, elements, or aspect ratio.
- **Medium lock — the first clause.** Open with the photographic register (「写实摄影，实拍」 / "Photorealistic photograph, shot on …") and keep every look-word photographic; concept-art, matte-painting, CG, illustration, and 3D wording is banned unless the user asked for that look (see Render register below).
- Deliver it as a **self-sufficient complete paragraph inside a fenced code block** — the user copies it verbatim — under a one-line heading `### {title} ({route} · {camera} · {ratio})`. Write it in the user's language; add the equivalent translation as a second code block only when the user asks for one (an equivalent translation, never a summary).
- **Specialized architectural terms stay in Chinese characters in both languages** (斗栱 / 庑殿 / 鸱吻 / 须弥座 …) — image models respond to these stably and Chinese-trained models read them natively; embed them directly even in English prose (e.g. "monumental 斗栱 bracket sets", "a white-marble 须弥座 terrace"). The nomenclature follows the orthodox tradition of the Song-dynasty 《营造法式》 (1103) and 梁思成《清式营造则例》 (1934); information content stays aligned across languages.
- A model that never saw the conversation can still paint the frame: every fact it needs (figure costume, architectural family, light direction) is stated inside the prompt itself — no "as above", no deixis.
- **Aspect ratio is a slot, not prose**: 9:16 unless the user names one; it appears in the heading and in the `aspect_ratio` param, never in the prompt body — but the framing is composed for it (a vertical hanging-scroll composition by default). An archetype with a natural ratio of its own (16:9 handscroll, 1:1 album) is worth one line of mention, never a second prompt or a ratio switch on your own.
- **Variants only on request.** When the user explicitly asks for several versions, write one prompt per density tier (dense / balanced / sparse) with complementary cameras (the three-camera set below) — each its own code block, all at the same ratio. Each is then its own quoted, gated generation (oxwai-media SKILL.md → The generation gate).
- **No quality-word or parameter piles** (8K / 4K / masterpiece / --ar): the aesthetic lives in the prose. Failure avoidance is one natural sentence at the paragraph's end, not a negative-prompt list — output a separate negative list only if the user asks or the target is an SD-class platform needing `negative_prompt`.
- Append a 2-3 line picture note (how to read the wonder sentence + the scale chain). Never output the gene table or rule names.

### The three purity gates (check before and after drafting)

1. **Pin the positive vocabulary**: the prompt lands at least one concrete form term each for elements/roof/plinth/decor (see the vocabulary tables). Generic labels — "Chinese palace", "ancient Chinese building" — are dead words. With the forms written out, the model has no room to drift Western — the strongest gate.
2. **Negative self-check (not output by default)**: glass curtain walls, Western spires/castles, billboard walls, kimono / torii / Japanese signage, scale-less scenery piles — banned from the prompt and from the picture concept. So is concept-art / matte-painting / CG-render / illustration wording, unless the user asked for that look.
3. **China-vs-Japan discrimination**: Chinese roofs are 庑殿 / 歇山 / 攒尖 with sweeping upturned eaves; 唐破风 or 千鸟破风 gables are Japanese — banned. Palette: vermilion-and-gold or blue-green mineral polychrome is Chinese; bare wood, grey tile and dry-landscape gravel read Japanese wabi-sabi — banned. English blacklist: wabi-sabi, zen garden, torii; never use bare "pagoda" — write the qualified form (密檐塔 dense-eave pagoda).

## Form vocabulary (lookup)

Principle: **write the form, never the generic label.** Terms below are the canonical Chinese forms (use them verbatim in prompts); the English after each term is the descriptor for English prose.

### High-impact entries (weave 2-3 per prompt)

**Flight of the roof**: 出檐深远 — deep-set overhanging eaves (梁思成's verdict on 佛光寺东大殿: the eave probes nearly four meters out) · 翼角起翘 — upturned wing-like corner eaves · 凹曲屋面 — gentle concave roof curve · 反宇 — upswept counter-curved eaves · 鸱吻脊兽天际线 — skyline silhouettes of 鸱吻 ridge tails and guardian-beast processions.

**Monumental structure**: 斗栱雄大 — monumental 斗栱 bracket sets (the 佛光寺 verdict: sections ten times the late-Qing size) · 铺作如林、层层出跳 — a forest of bracket sets, tier upon cantilevered tier · 檐下斗栱可数 — countable 斗栱 under the eaves ("countable" is the key word: it forces the model to draw the structure) · 以材为祖 — modular grandeur, every member scaled to the 材 unit.

**Layered order**: 重檐 — double-eaved · 密檐 — dense-eave tiers · 逐层收分 — storeys receding as they rise · 平坐朱栏 — 平坐 galleries with vermilion railings · 重重院落、进落有序 — courtyard after courtyard receding along the axis.

**Dream visions** (at least one per prompt): 城自山中长出、山城共生 — the palace city grown out of the living mountain, architecture and rock one organism · 浮岛露出岩底 — a floating island with raw rock and hanging roots exposed beneath · 云壑无底、桥跨深渊 — a bottomless cloud chasm, bridges spanning the void · 苔藓古木攀檐 — moss and ancient trees colonizing the roof ridges · 瀑布自殿身流出 — waterfalls pouring out of the building itself · 千楼万阁无穷尽 — endless repetition of pavilion frames receding beyond sight · 檐下璎珞垂链 — strings of tassels, chains and bells from every eave · 云瀑逆流 — cloud-waterfalls pouring upward against gravity · 星河贯殿、昼夜同天 — the Milky Way threading the halls, sunset and starfield sharing one sky · 崖壁巨像承殿 — colossal cliff figures with halls growing from their shoulders.

**The power of emptiness** (sparse tier): 计白当黑 — emptiness treated as substance · 大片空白交给云天 — two-thirds of the frame surrendered to empty sky and mist · 一痕远塔 — a far tower reduced to one pale stroke on the horizon · 一主一宾，别无他物 — one subject, one echo, nothing else · 万白一点 — a single dark accent in a field of pale emptiness.

### Roof forms & tiling

| Term | Rank / note | Prompt phrasing |
|---|---|---|
| 庑殿顶 | highest rank | 庑殿顶 hip roof |
| 歇山顶 | next | 歇山顶 hip-and-gable roof |
| 攒尖顶 | pavilions / towers | 攒尖顶 pyramidal roof |
| 悬山 / 硬山 | lower ranks | 悬山 / 硬山 gable roofs |
| 重檐 | rank multiplier | 重檐 double eaves |
| 密檐塔 | tower colossus | 密檐塔 dense-eave pagoda |
| 鸱吻 | ridge ends | 鸱吻 ridge-end tails |
| 仙人走兽 | corner ridges | 仙人走兽 procession on corner ridges, countable |
| 金琉璃瓦 / 剪边 | roof surface | gold glazed tiles / contrasting cut-edge borders |
| 瓦当 / 滴水 | eave line | 瓦当 animal-mask end tiles / 滴水 dripping-water tiles |

**The eave-gutter trio (檐沟三件套)** — lock into any eave/detail scene: 滴水瓦当 + metal rain chains + small hanging bronze bells. The discriminator against Western downpipe systems.

### Great-wood joinery (大木作)

朱红柱网 — vermilion column grid · 檐柱 / 金柱 — eave columns / inner 金柱 columns · 侧脚 — columns battered slightly inward · 生起 — corner columns rising bay by bay, curving the eave line · 阑额 — architrave bands between columns · 斗栱 / 铺作 — bracket sets · 出跳（最高八铺作） — cantilevered jumps, up to eight tiers · 昂 — slanted lever arms piercing the eaves · 月梁 — crescent moon beam · 举折 / 举架 — concave roof-curve system.

### Plinths & stonework (台基石作)

台明 / 多层台基 — platform course / stacked terraces · 须弥座 — Buddhist pedestal base · 汉白玉栏板望柱 — white-marble balustrades and posts · 螭首吐水 — dragon-head spouts along the terrace edge · 御路雕龙陛石 — carved imperial ramp · 踏跺 — stone stair treads · 石狮 / 铜鼎 / 日晷 — guardian lions / bronze 鼎 vessels / sundial.

### Joinery & finish (小木装修)

格子门 / 隔扇 — latticed door panels · 棂花（菱花 / 步步锦 / 冰裂纹）— lattice patterns (lozenge / interlock / ice-crackle) · 棂星门 / 牌坊 — ceremonial 棂星门 / 牌坊 gateway · 斗八藻井 — octagonal caisson ceiling receding in tiers · 平棊 — coffered flat ceiling · 钩阑 — balustrades · 宫灯 / 红绸幡 — palace lanterns / red silk banners.

### Polychrome & color (彩画)

金龙和玺彩画 — gold-dragon 和玺 polychrome on beams (Qing top rank) · 旋子彩画 — whirling-medallion polychrome · 苏式彩画 — Suzhou-style panoramic panels · 青绿叠晕 — layered mineral blue-green gradations · 箍头—藻头—枋心 — tripartite beam composition.

### Building types & real prototypes

The model knows these real buildings — **a prototype name locks form granularity, not mood** (mood always comes from the worldview anomaly and the lighting).

| Type | Form keys | Prototype |
|---|---|---|
| 殿 hall | 庑殿 / 重檐庑殿, 9-11 bays | 佛光寺东大殿 (Tang 857: 斗栱雄大, 出檐深远); 太和殿 |
| 楼阁 tower | 逐层收分, 平坐 mezzanine, hollow core | 独乐寺观音阁 (Liao 984) |
| 塔 pagoda | lit/dark storeys alternating / 密檐 | 应县木塔 (Liao 1056, 67.31 m, the world's tallest timber structure) |
| 亭 pavilion | 重檐攒尖, gilded finial | 祈年殿 |
| 台 altar | stacked round/square terraces, full balustrades | 天坛圜丘 |
| 廊桥 covered bridge | bridge pavilions alternating | 风雨桥 — wind-and-rain covered bridge |
| 壑 / 栈道 cliff walk | cliff-hung, half-cantilevered beams | 悬空寺 — the cliff-hanging temple |
| 城门 / 阙 gate | concave gate platform, wing galleries | 午门; 汉阙 — 阙 gate towers |
| 长廊 corridor | continuous double corridor | 颐和园长廊 (728 m) — the Long Corridor |

### Era registers

**唐风** — monumental 斗栱, deep overhangs, gentle eave lines, massive members, plain and stout, little polychrome (佛光寺, 应县木塔). **宋风** — 材-module proportions, 月梁, dense bracket sets, refined and lucid (《营造法式》 plates, 晋祠圣母殿). **清官式** — gold-and-vermilion splendor, strict rank (和玺 / 旋子 polychrome, curved ridges, triple terraces; 太和殿, 天坛). Default: don't lock an era unless the user names one; xianxia colossi usually take a **唐风 skeleton + 清官式 gold**.

### West → Chinese conversion table (reference-image entry)

| Original element | Chinese translation |
|---|---|
| Gothic spire / church tower | 密檐塔 / 阙楼 / 重檐楼阁 |
| Flying buttress | 斗栱 jumps / stacked 平坐 galleries |
| Rose window / stained glass | 藻井 caisson ceiling / 棂花 lattice panels |
| Glass curtain wall / modern tower | receding 重檐 tower body + 棂花 windows |
| Steel truss / suspension bridge | beam-and-bracket work / timber-stone covered bridge |
| Skyline of skyscrapers | receding palace-city skyline in depth |
| Japanese torii / 唐破风 | 棂星门 / 庑殿抱厦 |
| Roman orders / dome | 朱红柱网 / 攒尖 gilded finial |

### Figure anchor & substitutes

**Default figure**: one Chinese-robed figure seen from behind (no face), occupying only a corner of the lower edge as the last link of the proportion chain — sleeve and hairdo discernible, never stealing the building's scene. Variants: wide-sleeved back / ink-dark court robe / white-robed cultivator / straw-cloaked walker at the cliff.

Scale phrasings: 只占画面下沿一角 — occupying only a sliver of the lower edge · 渺小如棋子 — tiny as a chess piece · 比例链的最后一环 — the last link of the proportion chain.

**Substitute anchors** (pick one when "no figures"; scale-less empty scenery is forbidden): 一行飞鸟掠过檐下 — a flock of birds skimming beneath the eaves · 一叶扁舟浮于云海 — a tiny skiff adrift on the cloud-sea · 檐下成串宫灯 — strings of palace lanterns · 台前石狮铜鼎 — stone lions and bronze 鼎 vessels · 崖畔古松 — ancient pines at the cliff edge · 仪仗旌旗 — processional banners.

### Lighting & color families

Lighting — **xianxia route** (default): warm gold dawn / sunset gold / cloud-sea diffusion; the night variant uses silver moonlight + warm lantern points, still no neon. **Blueprint route** (cold variant — only when the user asks for the blueprint look): cold blue only describes structure (wireframe / blueprint overlay on walls and 斗栱, like an undeveloped layer), warm-orange lanterns as accents only. Shared: volumetric fog / cool-above-warm-below / warm-near-cool-far.

Three color families (limit the big areas, pick one per picture): 暖金粉霞 — pink-gold sky + warm gold light · 高调玉白 — porcelain-jade high key, faintly overexposed · 苍苔墨绿 — grey-green stone with moss + warm-gold window points.

**Render register (default): photorealistic photography.** Write every prompt as a real photograph of a place that exists: open with the medium lock (「写实摄影，实拍」 / "Photorealistic photograph, shot on …"), name a real camera position, lens, and light source, and describe materials as physical surfaces (stone grain, glaze, aged bronze patina, real mist). Never open with — or mention — 概念艺术 / concept art / 数字绘景 / matte painting / CG / 渲染 / illustration / 3D: those registers, like the blueprint look, are used only when the user explicitly asks for them. The wonder content (archetype, anomaly, transgression) stays exactly as this methodology defines it — only the register changes: an impossible scene photographed as real.

**Hard boundary**: whatever the route, warm light shapes the architecture, cold light only outlines — once cold light floods, the frame slides into neon-street. Both routes ban neon signage, holographic ads, flying cars.

## Scale-evidence system

"Huge" is unrenderable abstraction. Translate it into verifiable physical evidence: references, depth, occupancy, focal length, atmosphere. Every major decision must reinforce the same spatial illusion.

### The six-step scale causal chain

1. **Fix the macro form**: a clear silhouette, orientation, physical support, with 1-3 self-consistent scale facts (base-to-crown height / one opening's width / a span crossing the horizon / height relative to the cloud deck). Numbers alone create no scale — visual evidence must carry them.
2. **Lay micro density**: cover the macro form with **normal-size units the viewer knows** — doors, windows, railings, stairs, terraces, tile rows, colonnades, markets, roads (for organisms: scales, fur, veins, membranes, glowing organs). At distance they should merge into a dense grid, fine-line texture, or repeating surface pattern.
3. **Choose references**: objects of intuitively known size (person, skiff, cart, bridge, building, city block). References must be **tiny yet identifiable** — recognizable by silhouette or context; "a few pixels" is writable, legibility is not negotiable.
4. **Depth honesty**: references sit in the **far or ultra-far field, on the subject's depth plane** (at its feet or side). A near-field reference proves nothing — perspective exposes the near-large-far-small trick instantly.
5. **Allocate the frame**: self-consistent occupancy for subject / negative space / references (below), and decide which dimensions stay fully visible and which extend past the frame.
6. **Match the lens**: focal length, viewpoint, depth of field, atmosphere all serve the same spatial illusion — contradictions are forbidden.

**Pre-draft audit**: delete the word "colossal" — does the picture still read huge? Do macro scale, surface density, references, and atmosphere corroborate each other? Are references far enough and identifiable? Does the focal length explain the spatial relations? Is the crop intentional? Any "no" → fix the physics before adding detail.

### The multi-level scale chain

Every far-field frame carries **at least four progressively magnifying visible references**, with at least two occlusions or positional comparisons among them: life-level (figure, birds, pine, skiff) → artifact-level (door studs, railings, steps, window lattices, lanterns, bridge deck) → landform-level (gate pillars, peaks, celestial river, floating continent) → celestial-level (giant moon, sun, star-sea, cloud vortex, ring palace).

Recommended writing: the figure occupies ~0.3%-0.8% of frame (0.3%-0.6% for key colossus shots), **smaller than the 门钉 door studs or a column rivet**, birds smaller than a window lattice, peaks reaching only mid-pillar, the pillar occluding the moon's rim. Keep only identifiable costume color blocks and a walking silhouette. Unless the user explicitly wants near figures, **a figure over ~1% of frame fails the scale test**. Figureless scenes still need the full chain: birds → lattices → peaks → moon disc.

### Occupancy & off-frame extension

Occupancies are visual shares of semantic regions (occlusion allowed, not a 100% partition):

| Region | Range | Keys |
|---|---|---|
| Main colossus projection | 45%-65% | **extend past at least one side or the top** — without a full outline the architecture reads as landform the frame cannot contain |
| Effective negative space | 28%-42% | sky, cloud-sea, mirror, far mountains; **must carry air layering** (sparse birds, far silhouettes, graded cloud, low-contrast beams, reflections). Flat white/blue fog is not negative space |
| Action zone (with figures) | lower ~22%-32% | keep an unobstructed continuous path ≥30% of frame width ahead of the figure |

Three off-frame strategies: **boundless fragment** (multiple edges crop the subject — a partial of something endless); **one-complete + many-extended** (show one full dimension — base-to-crown height, or one full gate aperture — to set the contrast, extend the rest); **environmental overview** (world-at-a-glance only; subject still dominant with one clear reference). Forbidden: the whole colossus complete and isolated inside the frame (instant model-photograph), or the colossus filling the frame with no environmental negative space.

### Focal length & camera (the three distances 三远法)

Two lens strategies, never mixed in one shot: **extreme telephoto compression** (≈300-800 mm, distant, deep DOF) — the colossus presses flat against the viewer, references pinned onto it, collage-like; for walls, towers, confrontations. **Ultra-wide depth** (≈10-24 mm, distant or aerial) — volume across the sky, giant apertures, cross-terrain extent; the camera must stay far enough that the colossus is not a near prop. Aerial / near-axonometric for geometry, sections, sea-crossing mass — but never simultaneously claim "strong telephoto compression".

The three distances (郭熙《林泉高致》): **高远** — looking up from below; low wide-angle worm's-eye; abrupt momentum, the default for far-field colossi. **深远** — peering front-to-back; through gates and halls, layered recession; for palace clusters, corridors, courtyards. **平远** — near-to-far in panorama; handscroll horizontals; for establishing shots, skylines.

Auxiliary cameras: 仰借 — upward borrowing of skylight under the eaves · 框景 — framed by a moon-gate or doorway (dark front, bright back) · 漏景 — glimpsed through 棂花 lattice · 夹景 — flanked by 阙 towers and corridors converging on the main hall · 界画式俯瞰 — elevation-style 45° near-axonometric overview (only on request).

**The default single prompt takes the one distance the subject calls for**: 高远 worm's-eye for far-field colossi, 深远 for palace clusters and corridors, 平远 for skylines and establishing shots; a reference-image entry follows the original's camera (mapped to the nearest three-distances form and labeled). **Three-camera set — only for a requested variant set** (macro subjects): prompt 1 高远 worm's-eye; prompt 2 深远 or 平远; prompt 3 detail (仰借 / 框景 / 漏景 — eave shots must carry the 檐沟三件套); the variants must not be homogeneous.

### Atmosphere as measurement

Cloud decks, haze, fog, rain, snow, dust, spray, suspended particles, volumetric light are **rulers of distance and height**: let density vary with space (clear near, graded far); mark vertical distance with cloud-shadow bands and fog layers. Grazing light exposes relief and repeating-member density; backlight clarifies silhouette and skyline. Never bury the references or erase the subject's silhouette with atmosphere. **Severing the building's midsection with cloud is the single most effective height device** (see operators).

### Physical honesty checklist

Water needs a direction, bed, or exit; upward flow is proven by spray and highlight direction. Floating continents need thick mountain roots and rock strata, not thin slabs. The moon needs spherical shading and cloud occlusion, not a sticker disc. Gate openings need thickness, inner walls, and cast shadow. Stairs, bridge decks, and railings converge to one vanishing point. Reflections match position, light direction, and ripple. The colossus needs load-bearing cues: plinths carrying weight, column rhythm, storey-by-storey recession — "members under load" is what separates a Chinese colossus from a film-set facade.

### Monumental operators (巨构化算子 — far-field colossi must pass one)

1. **云霞锁腰** cloud-locked waist (郭熙: "to make a mountain high, showing all of it makes it low; lock its waist in mist and it is high") — sever the midsection with cloud, show only ridges and plinth. **The more hidden, the taller.**
2. **三大比例链** the three-greats proportion chain ("mountain greater than tree, tree greater than man") — extended to **city greater than building, building greater than person**: all three levels coexist in frame; the lone robed back (or substitute anchor) is the chain's measuring origin.
3. **形势分层** form-vs-momentum layering ("百尺为形，千尺为势" — a hundred feet is form, a thousand feet is momentum) — near field writes single-body form (countable members, materials), far field writes group momentum (stacked silhouettes, endless recession). Each prompt group covers at least one of each.

### Ambience operators (境化算子 — mid/near field, interiors, gardens, details; pick 1-2)

1. **光尘可见** visible light dust — one shaft of skylight, lattice light-rows, or hearth glow; floating dust and incense smoke take shape in the beam: air itself becomes material.
2. **静中一动** one motion in stillness (陈从周's "interest born of stillness") — all still but one thing: a fish flicking its tail, flower shadows crossing a wall, one thread of incense, a page turning itself.
3. **灵气微光** faint spirit glow — restrained supernatural light points (a crucible breathing brighter and dimmer, a jade slip self-luminous); small share, never sliding toward neon.

Mid/near field is exempt from the scale chain; it owes **material granularity** instead: wood grain, polychrome flaking, glaze, bronze patina legible. Detail close-ups use corner composition (马一角 / 夏半边 — Ma Yuan's one-corner, Xia Gui's half-side), with generous negative space.

## Wonder patterns & diagnosis

The heart of a wonder is the **impossible relation**; its measure is the **scale-evidence chain**; its temperament is **restraint**.

### Impossible-relation syntax

One **paintable subject-verb sentence** replaces abstract adjectives. "A spectacular dreamy fairyland" is void; "倒流天河托举重檐神廊" works. Test: the sentence must read in one second; a relation needing paragraphs of explanation gets redesigned.

| Category | Valid relations (examples) | Void writing |
|---|---|---|
| Celestial × architecture | a solid heavenly gate opens inside the giant moon, palaces beyond; palace rings growing along the sun's rim | "a big moon and a beautiful palace" |
| Gravity × water | celestial rivers flow backward out of the cloud-sea, bearing a continent; waterfalls falling through cloud into a star-sea | "many spectacular waterfalls" |
| Inside × outside | a sky-road passing through the moon's interior; behind the gate, a world larger than the one outside | "mysterious space, dreamland" |
| Mountain × structure | mega-pillars piercing from cloud floor to cloud ceiling; a floating continent inverted above the palace city | "tall pillars and floating islands" |
| Creature × city | a giant turtle bearing an entire palace city across the salt plain; a dragon's spine become a ten-li corridor | "a dragon and a palace" |
| Time × light | sunrise locked inside a door crack; starry night and dawn sharing the two ends of one celestial river | "gorgeous light effects" |
| Mirror × reality | the mirror-sea reflects the heaven that has not yet arrived; the mirage double larger than the real | "pretty reflections" |

### The twelve wonder archetypes

One archetype per picture as the main wonder; borrow at most one other's scale reference; never lay two main relations in one frame.

| # | Archetype | Impossible relation | Composition | Mood |
|---|---|---|---|---|
| W01 | 月内天门 Gate inside the moon | a mountain-scale gate opens inside the giant moon, palaces beyond | offset moon + foreground ridge occlusion | stillness |
| W02 | 天河托城 Rivers upholding a city | several celestial rivers flow backward from the cloud-sea, bearing a continent-scale palace city | low-angle + open sky on one side | grandeur |
| W03 | 镜海预映 Mirror-sea premonition | the mirror water pre-reflects the next heaven not yet reached | central action axis + flanking mega-pillars | arcane |
| W04 | 通天柱廊 Pillars through the clouds | mega-pillars pierce cloud floor to cloud ceiling, ring palaces on the crowns | one-sided colonnade + broad cloud-sea | austere |
| W05 | 月内天路 Road through the moon | a white-jade road passes through canyons inside the moon, not toward it | arc leading line + celestial off-frame | deep |
| W06 | 落星为瀑 Starfall waterfall | the celestial river falls, pierces the cloud deck, drops into a star-sea | vertical depth + figure low to one side | sublime |
| W07 | 倒悬天阙 Inverted heaven | a colossal palace inverted in the sky, its eave-corners the peaks below | top-weighted frame + wide emptiness below | uncanny |
| W08 | 日轮宫环 Sun-rim palace ring | heaven grows ring-wise along the sun's rim, the sun disc its central court | central celestial + incomplete ring | divine |
| W09 | 云涡神阶 Cloud-vortex stairs | stairs spiral up the inner wall of a giant cloud vortex, ending in clear sky | vortex curve + minuscule figure | ascension |
| W10 | 巨物套层 Colossus within colossus | the earlier "giant moon" is only one 门钉 on the ultimate gate | extreme near crop + scale inversion | shock |
| W11 | 穿星殿宇 Hall through a morning star | the main hall grows out of a morning star, starlight flowing along the eaves | distant destination + broad road ahead | agile |
| W12 | 门后世界 World behind the gate | behind the gate, not a courtyard — a complete world of continents | gate-pillar framing + open center | vast |

Ultra-rough input selects directly from W01-W12; rough input matches the user's subject, then tunes the subject-verb sentence.

### Five transgression forms (破格五式, ~15% of frame weight)

Official Chinese architecture is axisymmetric and progressive; written straight it stiffens into rigidity. The prompt breaks the grid once: 1-2 transgression elements at ~15% weight. **Break scale in one place only; never break the form vocabulary.** "More restrained" → 5% or off; "wilder" → 30%.

**歪斜错层 tilt & offset** — the isle leaning yet stable / towers stacked askew but standing / a fractured plinth continuing in mid-air. **反重力 anti-gravity** — an inverted city growing ridge-down / cloud-falls pouring upward / an impossible bridge biting its own tail / stairs rising to heaven then folding back. **器物巨构 artifact colossi** — a mountain-scale bronze 鼎 or censer as the hall's base, cloud-sea pouring from its mouth / chime-bells stacked into a tower / a giant compass or sundial paving a plaza / a bronze mirror set into the roof reflecting another city. **神话生物 mythic fauna** — a giant turtle bearing an isle / 鲲鹏 threading cloud / a whale swimming the cloud-sea / dragon-spine corridor / cranes rising off the star-river. **元素错位 element displacement** — the cloud-sea is actually a flowing star-river / mirage doubles (translucent, inverted, larger than the real) / raindrops hanging unfallen / tile rows rippling like water / petals flying back into the branch.

### Density tiers (疏密三档)

The first law of Chinese composition (邓石如: "疏处可以走马，密处不使透风，常计白以当黑" — sparse enough to race horses, dense enough to admit no wind; count white as black). One tier per prompt (default: balanced), orthogonal to camera.

| Tier | Law | Element budget |
|---|---|---|
| **密 dense** | dense enough to admit no wind | everything on — members, anomaly, transgression, high-impact entries; maximal colossus (still honoring off-frame + air layering) |
| **均 balanced** | sparse-dense interleave | one subject standing, one anomaly, at most one transgression, entries cut to 1-2, ~20% breathing room |
| **疏 sparse** | count white as black | ≥60% negative space; the subject recedes to one stroke or one corner; exactly one finishing point (one crane / lantern / figure / bell); transgression may be zero; half the word count |

**Sophistication comes from the courage to leave things unwritten.**

### Failure diagnosis

| Symptom | Cause | Precise fix |
|---|---|---|
| Beautiful but not awesome | no impossible relation | rewrite "architecture + celestial" into an explicit verb relation |
| Looks like a model / bonsai | missing scale chain & air layering | add multi-level references, occlusion comparisons, near-far contrast; pass a monumental operator |
| Drifting Western / Japanese | forms not pinned | land concrete form terms in the prompt; run the purity gates |
| Cyber-nightclub look | cold light flooding / neon elements | warm light on architecture, cold only as rim; delete all signage-class elements |
| Frame too full | element pile-up, no negative space | delete half the auxiliary elements; fill negative space with air layering, not new buildings |
| Frame too empty | negative space without depth evidence | add far silhouettes, sparse birds, graded cloud — no new subject |
| Colossus without pressure | fully framed / camera too high | off-frame extension + low worm's-eye + foreground cropping |
| Figure steals the scene | too large or too active | shrink to 0.3%-0.8%, color blocks and silhouette only, back to camera |
| Gaudy cheap decoration | transgression overdose | pull transgressions back under 15%; break scale once only |
| Looks like a tourist photo | no surreal layer | weave in at least one worldview anomaly |

### Pre-delivery self-check

- [ ] The wonder states in one subject-verb sentence, readable in a second?
- [ ] A multi-level scale chain is pointable (≥4 references, ≥2 occlusions/comparisons)?
- [ ] References far-field, same depth plane, <1% and identifiable?
- [ ] Main colossus 45%-65% with at least one off-frame extension? Negative space 28%-42% with air layering?
- [ ] Focal length, camera, DOF, atmosphere mutually consistent?
- [ ] Opens as a real photograph (medium lock), with no concept-art / matte-painting / CG / illustration wording — unless the user asked for that look?
- [ ] Concrete form terms landed for elements/roof/plinth/decor? Purity gates passed?
- [ ] Water, floating bodies, celestials, openings, reflections physically self-consistent?
- [ ] Transgression ≤15%, scale broken in one place only?
- [ ] If a translation block is provided, information-aligned with the original? Chinese technical terms (斗栱 / 庑殿 / 鸱吻 …) present in both language versions?
- [ ] Self-sufficient paragraph (no "as above", no unexplained deixis), delivered in a code block? No quality-word or parameter piles?
- [ ] Failure avoidance targets this frame's actual risks (not a generic negation stew)?

## Worked examples (granularity demos, not sentence templates)

### Example 1 | 天河托城 (dense · 高远 worm's-eye · 9:16)

```
Photorealistic photograph of a colossal palace city, viewed from far below in steep upward
perspective: three celestial rivers flow upward out of a ten-thousand-foot cloud-sea, their
waters bearing a continent-scale imperial city of 重檐 double-eaved halls grown out of the
living rock, 朱红柱网 vermilion column grids and dark-gold 斗栱 bracket sets receding tier by
tier, a skyline of 鸱吻 ridge tails piercing the cloud layers, strings of 宫灯 palace lanterns
and small bronze bells hanging beneath the eaves, and 螭首 dragon-head spouts along a triple
white-marble 须弥座 terrace dropping water into the sea of clouds. In the foreground, one wet
corner of white stone stairs and a cropped 阙楼 eave; in the middle distance a lone figure in
ink-blue court robes seen from behind stands on the stairs, occupying only a sliver of the
lower edge, smaller than the 门钉 door studs on the terrace, the stairway winding up and
vanishing into drifting mist. The city's middle section is severed by flowing cloud so only
rooflines and terraces show; far beyond, an immense moon hangs where the Milky Way begins,
birds smaller than window lattices. Warm sunset gold as key light, diffuse glow off the
cloud-sea, warm near and cool far, unified in a moss-green and grey-stone color family with
aged bronze accents; the subject fills about sixty percent of the frame and bleeds past the
top edge, leaving layered atmospheric sky. Keep the 斗栱 countable, columns vertical, and all
water flowing one direction; avoid glass curtain walls, Western spires, neon signage,
Japanese torii, duplicated figures, text or watermarks.
```

(In a Chinese conversation the same example is written in Chinese — same information, the same canonical terms; one prompt, one code block.)

### Example 2 | 檐角一隅 (sparse · 漏景 lattice-glimpse · 9:16)

```
Photorealistic close-up photograph, in the spirit of 计白当黑 (counted white as substance): through one
冰裂纹 ice-crackle lattice window pane, only a single corner eave of a colossal structure is
framed, tile rows glinting like slow water, a bead of water sliding down a metal rain chain
from a 滴水 end tile, moss and aged patina legible on a small bronze bell, one crane skimming
past the ridge, smaller than the lattice. Six tenths of the frame surrender to graded mist
and a single pale stroke of distant mountain; 高调玉白 high-key jade-white monochrome, faintly
overexposed, silver moonlight as the only key light, one warm golden 宫灯 beneath the eave as
the sole accent. Keep tile texture coherent and the bell clapper still; avoid extra
architecture, neon, text or watermarks.
```

## Generation path (via the oxwai-media skill)

**Flow: collect (oxwai-media SKILL.md → Phase 1) → quote → `gen --dry-run` (or `task` for a task-based entry) → generate — one prompt, one image, under the image family's consent default (on) with the ★ plan stated in one line; the ask round happens only when the user asks about models / cost / options or switched the image family to confirming.** `<model>` below is whatever the user chose (the ★ cheapest-capable pick by default); the shortlist ids are placeholders — take candidates from the live list each time, never from this example.

```bash
# 1. Quick list for the image shortlist (read contracts per the oxwai-media skill (Phase 1))
node <oxwai>/oxwai.mjs models --type image,image_tool   # image entries + image-processing tools, with cost ranges

# 2. Quote — batched over the shortlist at the planned params
node <oxwai>/oxwai.mjs estimate -m <a>,<b>,<c> -p aspect_ratio=9:16 -p resolution=1K

# 3a. Text-to-image — submit the group's prompt paragraph in the user's language.
#     One call, one image — the single prompt:
node <oxwai>/oxwai.mjs gen -m <model> \
  -p prompt="$(cat prompt.txt)" -p aspect_ratio=9:16 -p resolution=1K --dry-run
node <oxwai>/oxwai.mjs gen -m <model> \
  -p prompt="$(cat prompt.txt)" -p aspect_ratio=9:16 -p resolution=1K

# 3b. Reference-image entry: pass the user's reference image in the entry's inputFiles slot;
#     the prompt describes the new scene only (the conversion table translated it);
#     local file → base64 data URL
node <oxwai>/oxwai.mjs gen -m <model> \
  -p image=https://.../ref.jpg -p prompt="..." -p aspect_ratio=9:16 -p resolution=1K --dry-run
```

Notes:

- `<oxwai>` = the oxwai-media skill's scripts directory — load that skill for runner detection (node / python / sh) and the full command semantics.
- `--dry-run` first, and the command by `taskBased` (`gen` for sync entries, `task` for task-based ones such as minimax-h3-image) — oxwai-media SKILL.md → Phase 3.
- Prompt length: stay within the chosen entry's advertised cap — compress prose, never truncate.
- Quotes inside the prompt: pass via `--params-json '{"prompt": "...", "aspect_ratio": "9:16"}'` when shell quoting gets hairy.
- Exactly one image is generated per request, from the single prompt. Only a requested variant set produces more prompts, and each of them is its own quoted, gated generation. If the image drifts (miniature / cyber / European pastiche), diagnose via the failure table, fix the prompt, and regenerate — a regeneration is a new paid call, so it passes the generation gate too.
- The aspect ratio is the slot value — 9:16 unless the user set one in the round.
- Post-processing a delivered image — 去背景 / 擦除 / 高清放大 — resolves the tool entry live from the step-1 pull (`--type image,image_tool` includes the `?type=image_tool&client=agent` entries; the full recipe is in the oxwai-media skill's references/models.md): **去背景 → `remove-background`** (`scene`: general / human / product), **擦除 → `erase-image`** (`scene`: `selected_area_erase` + `area` normalized coords or `maskUrl` mask / `full_screen_text_erase`), 高清放大 → `upscale-image`. Each is its own quoted paid call (`gen` — `taskBased` per entry; the image goes in the entry's `inputFiles` slot as a **public https URL** — tool models reject a base64 data URL with HTTP 400, unlike generation models, so a local file must be hosted at a URL first), under the image family's consent default and only when the user asks for that processing.
