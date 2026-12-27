# Kling 4.5 anime-combat video creation

> **Source**: adapted for oxwai-media from the kling-pe skill built on Li Yue's field-tested
> "Kling 4.5 Preview moderation-safe playbook" methodology (X @liyue_ai, 2026-12-19), including
> its anime-combat direction layer. This file is self-contained: it takes a rough user idea all
> the way to a submitted Kling generation task.

## When to load this

The user wants an **animated fight / duel video** on Kling, or names no model but the brief
matches any of:

- Trigger words: "可灵", "Kling", "kling 4.5", "动漫打斗", "动画打斗", "二次元打斗", "作画",
  "二创视频", "anime fight", "anime combat", "sakuga", "fight scene"
- Subject signals: 2D anime / cel / 2.5D / Chinese 3D-animation duels, brawls, showdowns;
  film/game IP fan-made combat (the high-risk zone for copyright moderation)

On a match: read this whole file before writing anything. If the user names Kling but the brief
is **not** animated combat (e.g. live-action realism), use only Steps 1-4 + Step 6 and skip the
Step 5 direction layer.

Write the compiled prompt in the user's language — Chinese and English both work on Kling; the
four-segment headers below are given in English with Chinese equivalents. Terminology pairs
(English + Chinese written together) are the most robust across moderation channels.

## Model resolution (eco first, fuzzy-matched against the live catalog)

**The catalog is the single source of truth and ids drift — re-resolve every time; never
hardcode.**

```bash
node scripts/oxwai.mjs models            # quick list; look for series=kling rows
node scripts/oxwai.mjs models --json     # verify the matched entry's params/capability/limits
```

Resolution rules, in order:

1. **Fuzzy match**: among `series=kling` entries, find ids containing both `kling` and `4.5`
   (a user saying "kling-4.5" may map onto inconsistent spellings such as `kling-4.5-eco` or
   `kling-v4.5-preview`).
2. **Eco first (the standing preference for this flow)**: when several match, default to the
   `-eco`-suffixed one and mention the standard twin exists (fixed pricing, for when cost
   predictability matters). Skip the generic both-variants menu — this flow's single
   confirmation round replaces it.
3. **Quote stage (询价) — mandatory before anything billable.** Price the candidates with one
   batched call at the planned draft params:
   `estimate -m <eco-id>,<preview-id> -p resolution=480p -p duration=<n>`
   (a second call at `resolution=1080p` when quoting the final). With the API key set this is
   the server-side pre-hold caliber: `estimated_cost` on a task-based model is exactly what a
   submit freezes; eco entries also carry `max_cost` (worst case across the fallback chain) —
   report both, always labeled estimates. A model that cannot be priced comes back as
   `{model, error}` without blocking the rest — that error is precisely what a submit would
   hit, so drop that candidate and say so. No key configured → the CLI falls back to a local
   approximation from catalog pricing and labels it; treat those figures as rougher.
4. **Fallback**: if no 4.5 exists in the catalog, take the newest kling-series entry by
   `releasedAt` and tell the user about the version change.

### The two 4.5 twins (snapshot at time of writing — verify against the live catalog)

| | `kling-4.5-eco` (default pick) | `kling-v4.5-preview` |
|---|---|---|
| Positioning | Multi-image reference, dynamic low pricing | Great for animation, cinematic shots |
| Reference ability | **1-6 all-round reference images**, bound in the prompt as `@图1`~`@图6` (Chinese prompt) / `@Image1`~`@Image6` (English prompt) | **Single first-frame image** (optional last frame, must pair with the first) |
| Modes | reference / t2v | i2v / t2v |
| Duration · resolution | 3-45 s; 480p (cheap draft) / 1080p (final) | same |
| Aspect ratio | 16:9 (default) / 4:3 / 21:9 / 1:1 / 3:4 / 9:16 | same for t2v; i2v follows the first frame, not selectable |
| Pricing | eco price-comparison chain, dynamic (snapshot: ~25 cr/s @480p, 62 cr/s @1080p) | per-second (snapshot: 50 cr/s @480p, 185 cr/s @1080p) |
| Command | `task` (taskBased) | `task` (taskBased) |

**The reference strategy branches on this** (the source methodology assumed Kling takes only a
single first frame; the oxwai eco twin supports all-round reference, so the strategy upgrades):

- **Eco default path (split binding)**: pass character and scene images **separately** —
  `@Image1` = hero, `@Image2` = rival, `@Image3` = scene/landmark. No same-ratio composite frame
  needed. Reference images with a single subject each give the highest fidelity.
- **Preview path (single composite frame)**: follow the source methodology — put every on-screen
  character's design and the unified art style into **one** first-frame image whose aspect ratio
  exactly matches the target video (a 16:9 video gets a 16:9 first frame); otherwise the forced
  crop deforms the opening or drifts the style.
- **Pure text-to-video**: with no reference images, design a high-recognition opening hook for
  the first 1-3 s (fisheye low-angle from inside a prop, extreme backlit silhouette, a reflection
  in a weapon).

### Cost anchors (dynamic — the quote stage is authoritative)

Eco 45 s: ≈1125 @480p / ≈2790 @1080p; eco 5 s: ≈125 @480p — local-approximation snapshots
for orientation only. Report the numbers the quote stage (rule 3 above) returns, in the
server's pre-hold caliber. **Long videos are real money: always draft at 480p first** (see
"Generation path").

## Compiling the prompt — six steps

Mission: compile the user's idea, rough sketch, or draft into a Kling prompt that is sharp,
style-stable, narratively coherent, and unlikely to trip copyright or safety moderation. The
rougher the input, the more this file orchestrates.

Non-negotiable principles:

1. **Intent first**: never change the characters and their number, key props, setting, causal
   chain, or outcome the user set; subjects, shot sizes, styles, and colors the user stated are
   obeyed as written.
2. **Structure first**: always reorganize into the standard four-segment structure — no synonym
   rewriting. A draft that is already well-structured may keep its segmentation and timeline, but
   must still gain the spec lock and the sound segment.
3. **Zero proper nouns**: no series names, character names, organization names, technique names,
   or canon place names anywhere in the prompt — including mentions in negated form.
4. **One best version**: output exactly one prompt, the best-judged one; multiple versions only
   when the user explicitly asks to compare. On a broad topic where the user wants to pick a
   direction first, offer 3-5 concept options before the full prompt.
5. **Only submittable content**: analysis, moderation tactics, and revision reasons never go
   inside the prompt — put them in the delivery notes outside the code block.
6. **Minimal clarification**: complete anything reasonably inferable; merge remaining
   result-changing ambiguities into one question.

### Step 1: Specs and reference strategy

Fix four specs and write them into the prompt's first segment: aspect ratio (default 16:9),
duration (default 45 s, range 3-45), resolution (480p draft / 1080p final), and art-style school
(theatrical cel, 90s film, fluorescent pop, ukiyo-e, AAA game capture, live-action cinema, …).

**Hard medium lock**: state the core render feel and optical signature plus a negative constraint
against drift — for 2D, "no 3D modeling or photoreal CG"; for photoreal, "no cheap plastic CG
look"; for game capture, lock the camera perspective and HUD discipline.

Pick the reference strategy per the capability table above (eco split binding / preview
same-ratio composite / pure-t2v opening hook). Two most stable openings: **solo reveal** — the
first frame (or `@Image1`) holds a single hero close-up, letting the model lock face, costume,
and line quality for 3-4 s before the rival breaks into frame; **standoff** — both fighters
on-screen in stance, exchanging blows from second zero. Many characters → several clips locking
1-2 each, or one frontal group close-up.

### Step 2: Copyright and moderation de-sensitization (visual translation)

The platform reviews with **semantic-level LLM copyright judgment + risky-action word
co-occurrence screening** — deleting the series and character names alone still gets caught.
Think of it as briefing an artist who has never seen the original: describe only the visible
geometry, colors, materials, lighting, and physical motion.

| Dimension | Forbidden | Visual-translation writing |
|---|---|---|
| Characters & organizations | Series/IP names, character names, org/faction names, trademarks | Decompose into hair style and color, facial features, headband/accessories, garment cut, palette and motifs (e.g. "black mandarin-collar long coat embroidered with crimson cloud patterns") |
| Props, techniques & powers | Named moves, eye-technique names, signature finishing-move titles, legendary weapons/spells | Decompose into shape, color, size, motion (e.g. "three black commas in a crimson iris rotating and interlocking into a three-leaf pinwheel", "a thirty-meter translucent orange-glowing samurai-armor colossus") |
| High-risk action word roots | 爆炸 explode, 轰碎 blast apart, 刺穿 impale, 血腥 gore, 斩杀 slay, 折磨 torment, 恐怖 horror, 毁灭 destroy, 狂暴 berserk | Same visual force, safe words: bloom, surge, knock back, crumble, sweep past the robes, oppressive presence, crimson full moon, dissolve into light dust or embers, comedic exit |

Two hard disciplines:

- **Co-occurrence screening**: within one long prompt, never combine "modern city / subway /
  campus / high-rises / dense crowds" with word roots like "explode / blast / bombard / destroy
  / strike" — the co-occurrence gets the whole segment rejected.
- **Translation rule**: write only "what it looks like, what color, how it moves" — never "what
  it is called". Works for anime, film, and game IP alike.

### Step 3: Scene engineering (dry climate + landmark anchor)

Beyond passing review and locking characters, the two most common failures are **mushy frames**
and **off-world scenes**.

- **Subtract weather**: dense rain streaks, water mist, thick smoke, and violently fluttering
  foliage are high-frequency noise that eats the model's motion budget and washes out crisp line
  work. Unless the user insists, default to a cloudless sunny day, clear dusk, or a crisp
  moonlit night — and lock it in the spec segment: "no rain, no fog, no water-vapor haze, frame
 通透 sharp and clear throughout".
- **Anchor with landmarks**: don't swap the battlefield for a jarring generic clearing just to
  keep the frame clean (a pure-white plaza of stone pillars instantly breaks the world for anime
  characters). Never write canon place names — instead write the most recognizable architecture
  and terrain signatures, e.g.: ninja-village style — dark traditional tiled roofs, wooden
  turrets, crisscrossing black utility poles and overhead wires, warm lantern-lit flagstone
  streets, four giant carved faces side by side on the distant cliff, a clear full moon; canyon
  finale style — two hundred-meter stone figures facing each other in a hand-seal stance, a wide
  waterfall and dusk glow; pocket-dimension style — jagged giant cube pillars staggered high and
  low in dark-gray void.
- **Hard style lock**: the style segment must state the target texture plus the negative
  constraint, e.g. "strictly locked to pure 2D hand-drawn cel shading with razor-sharp dark line
  work; no 3D modeling or photoreal CG; no dialogue, no subtitles, no watermark".

### Step 4: Four-act storyboard and five techniques

Writing just "two fighters battle fiercely" makes the model swing weapons in place on loop.
Before choreographing, answer the **director's three questions** (all genres, not just combat):

1. **Where is the audience standing right now?** Fix the viewing position and viewpoint per shot
   (bystander reads spatial relations / close tracking reads speed / POV reads predicament);
   camera moves are derived from this answer, not picked from a lens-word list.
2. **When does the audience know?** For each key reveal (danger, reversal, trump card), fix
   whether it lands before the character (suspense), with the character (startle), or after
   (relish). Stay consistent within one foreshadowing thread, and leave re-watchable clues.
3. **Where does the ink go?** — **the detail-allocation rule**: three kinds of shots get written
   out in full — the contact moment that decides the fight, the shot that establishes or
   overturns spatial relations, and the moment information is revealed. Routine footwork,
   transitions, and already-rhythmized exchanges are delegated to the model ("continuous
   high-speed exchange" plus one or two representative moves). Test: if this passage were
   rewritten another way, would the one look the audience must see still be guaranteed? If yes,
   delegate; if no, write it out.

Split the total duration into acts with clear progression (45 s → four acts; 30 s → three;
10-15 s → two or three):

| Act (45 s baseline) | Job | Key points |
|---|---|---|
| 0-11 s · opening handoff and high-speed probing | Smoothly carry the first-frame/reference composition into close-quarters fast offense | Weapon clashes and the first short burst; establish the offense-defense rhythm |
| 11-22 s · technique trade-off and momentum reversal | A real back-and-forth | Signature-move close-ups (hand seals, prop refraction, clones, spatial counters); the advantage flips |
| 22-35 s · core climax and the tempo-shift node | The most memorable beat of the film | A 3-4 s bullet-time ultra-slow shot snapping back to real time; or a 2-3 s high-contrast palette-inverted pocket-dimension crush and forceful escape |
| 35-45 s · final collision and slow-motion ending | Resolve | The two strongest effects meet head-on; high-speed camera work resolves into a slow, wide establishing shot; the character freezes against the landmark backdrop |

Embed five quality techniques inside the acts:

1. **Alternate unconventional camera moves**: Dutch-angle low ground tracking, whip-pan hard
   cuts on teleport, extreme wide fisheye, 360° tight orbit, weapon/prop-locked POV, 180°
   sky-flipped rotation, and seamless object-wipe transitions via birds, water droplets, pillars.
2. **Smears and impact frames**: write `Smear Frames` explicitly into high-speed action; insert
   a `0.3-0.5 s pure black-and-white high-contrast hand-drawn impact frame` at hard weapon
   contact or ultimate-move impact. Keep exactly one "slow-then-fast" tempo-shift node at the
   core climax.
3. **Clean backgrounds for fine close-ups**: during hand-seal, extreme-macro iris-pattern, or
   micro-expression close-ups, switch the background to a pure clear sky, deep-blue night, or a
   flat light curtain.
4. **Sound-picture sync design**: list SFX and music as their own final segment with concrete
   foley and sync nodes — leave nothing blank for the model to score randomly.
5. **Special-medium camera discipline**: game-capture stays locked to third-person over-shoulder
   or fixed first-person with a minimal HUD pinned to the screen edge; documentary/interview
   styles keep restrained handheld or locked-off frames.

### Step 5: The anime-combat direction layer (enter for animated fights)

Use whenever the subject is an animated form (2D hand-drawn / cel / 2.5D / Chinese 3D animation)
with fighting, dueling, or exchange intent. Goal: upgrade from "two characters blasting effects
at each other" to "a legible, weighty, rhythmically directed sakuga exchange".

**Receiver performance — where impact feel comes from.** Industry axiom: how hard a hit lands is
read off the one taking it, not the one throwing it.

- **Receiver three states** (the complete narrative of a heavy blow): **Brace** — the receiver
  absorbs the contact: blocking arm deforms, heel grinds into the ground, cloth goes taut, but
  the center of gravity holds; **Strain** — the support is about to give (knee bends lower, heel
  pries up, palm root slips) — this is the beat worth drawing most finely; **Break** — the
  support gives way: the center of gravity is surrendered, displacement, stagger, or a fall,
  direction obeying the incoming force.
- **Force transmission chain** (every link can be on screen): contact point → local deformation
  at contact → center-of-gravity displacement → support response (ground cracks / beams sway) →
  cost carried forward (next beat on the same side re-positions, switches hands, steps back half
  a pace).
- **Follow-through and the back half**: the action ending is not the description ending — the
  stagger while recovering stance, the weapon's spring-back tremor, the second bounce of the
  knocked-away fighter are all extensions of the weight. Write the attacker's strike by working
  backwards from "what deformation the receiver will show".
- **Rolling damage**: a taken punch stays visible in later action (guarding the ribs while
  striking, landing without trusting the hurt leg) — it does not reset.

**Sakuga grammar** (terms the model knows and that measurably change the look; write each once
in English — pairing the Chinese equivalent once is the most robust across channels):

| Term | Example phrasing | Effect |
|---|---|---|
| on ones / on twos (一拍一/一拍二) | "on twos throughout, switching to on ones the instant the blades meet" | Doubled frame density at decisive moments = perceived acceleration |
| Smear Frame (高速残影) | "the arm stretches into three fan-shaped afterimages (Smear Frames) mid-swing" | Animation-native speed expression, better than realistic motion blur |
| Impact Frame (黑白冲击帧) | "at the instant the heavy punch lands, insert a 0.2 s pure black-and-white high-contrast silhouette frame (Impact Frame), then return to color" | Hard-contact weight; best paired with a beat of silence |
| speed lines / focus lines (速度线/集中线) | "the background pulls focus lines pointing at the fist; speed lines rake the frame along the swing" | Direction of force made visible |
| Spacing (关键帧间距) | "the first three frames of the airborne downward chop widen in spacing; the frame before contact nearly coincides with the contact frame" | Frame-level acceleration and accent |
| hold (顿帧) | "hold the same position two frames after impact before the rebound" | The 'nailed-down' feel of a hit |
| silhouette separation (剪影分离) | "when the two overlap in a clinch, separate ownership by outline and value contrast; keep the contact point legible" | Readability insurance for high-speed melees |
| hit-effect shape language (打击特效形状语言) | "hard collisions split into sharp straight fractures; heavy pressure blooms arced shock rings; energy hits suspend slow-falling particles" | Different forces get different shapes — not everything is an explosion cloud |

Three-part action structure (the twelve principles' anticipation–action–follow-through):
**anticipation** (wind-up, weight sitting back, cloth flicking the wrong way) → **action**
(smear + speed lines + impact frame) → **follow-through** (limbs overshoot and rebound, hair and
cloth settle half a beat late). Action without anticipation reads as teleporting; contact
without follow-through reads as hitting nothing.

**Camera discipline** (combat-specific, layered on Step 4's system):

- **Shot-size division of labor**: wide shots manage space and footwork, mediums manage
  offense-defense exchanges, close-ups manage emotion and contact detail. Any large-scale
  technique (area effect, giant object, terrain change) gets at least one wide shot to establish
  its footprint.
- **The 180° line**: by default stay on one side of the axis within a single exchange; cross it
  only with cover — the character themselves crossing camera, the camera swinging across with
  one big strike, or a neutral-direction insert (dead-front / dead-back) as a bridge.
- **Separate camera acceleration from character acceleration**: camera brakes first while the
  character still flies (incoming pressure); camera leaves first while the character holds
  steady (pulling detachment). Synchronized is flat; offset is drama.
- **Three climax moves** (pick one per fight, don't stack all): **ramp-and-snap** — a 0.3-0.5 s
  slow-motion orbit in the instant before contact, snapping back to real speed on impact;
  **push-through** — the camera rockets along the attack's trajectory, passes through the
  contact point, and lands on the receiver's deforming face; **impact-frame silence** — B/W
  impact frame with all sound pulled for one beat, then sound and debris erupt together as
  color returns.
- **Scale anchors for giants and area effects**: a huge object must enter frame with a human
  scale reference (a person beside its toe, a weapon reflecting a whole row of figures) —
  otherwise it is big but not heavy.

**Fight arc** (combat's narrative function — writing character and power through action):

- **Style is character**: the cautious one probes and guards center line first; the arrogant one
  opens his guard to bait; the veteran leaves an out in every move. The personality gap must be
  readable from the choices made in the exchange.
- **Standard arc** (mapped onto the four acts): standoff (spatial and power relations
  established) → probing (mutual reads, rhythm set) → imbalance (one side gains the upper hand,
  costs appear) → reversal (**trading earned cost for an opening — the capital of the reversal
  must be planted in advance**: a spot wounded earlier, terrain damage left behind) → decision
  (strongest single strike + resolution).
- **Every move changes the conditions of the next**: damage taken, distance changes, a dropped
  weapon, broken ground are the preconditions of the next move. A reversal out of nowhere is a
  dead scene.
- **Environment participates with direction**: damage obeys the force's direction; damage must
  change later play (shattered ground makes footwork treacherous, a snapped pillar seals the
  retreat); the aftermath stays until the end — nothing auto-repairs.

**Sound-picture offset** (the time gap between sound and picture is rhythm's hidden weapon;
pairs with Step 6's sound segment):

- **Sound arrives early**: the whoosh of a heavy strike lands 2-3 frames before it enters frame
  (the viewer's neck tightens first).
- **Sound arrives late**: the thud lands half a beat after impact — weight; simultaneous sound
  is "crisp", crisp suits light quick exchanges, heavy hits must lag.
- **One beat of silence**: for the single heaviest hit of the film, pull all sound for 0.2-0.3 s
  (only breathing or a single tinnitus tone), then the echo erupts together with the picture.
- **Aftermath sound narrates**: the second sound of a distant structure taking load (a beam's
  delayed groan) says more about the scale of destruction than another slash would.

**Decisive contacts are written as "three frames"**: one frame before contact (anticipation and
spacing), the tightest frame at contact (deformation and support), one frame after the break
(displacement and follow-through) — write these three in full; the model fills in the between.

### Step 6: Four-segment output and self-check

Output the submittable prompt in a code block, four fixed modules (English headers given first;
the Chinese equivalents in 【】 work identically on the Chinese channel):

```text
[Core art style & clarity specs]
Duration, aspect ratio, resolution, medium-school definition, clarity declaration (no rain,
no fog), palette-contrast plan, anti-drift negative constraint, no subtitles / no watermark
(and dialogue state).

[First-frame composition, scene & character lock]
First-frame camera setup and frame detail + dry-climate and landmark-anchor description +
per-character pure-visual lock (hair, face, costume, weapon, palette).

[Timed multi-act camera & choreography]
0-11s [act name]: concrete camera moves + action linkage + effects and impact frames.
11-22s [act name]: transitions + fine close-ups (clean background) + offense-defense reversal.
22-35s [act name]: core-climax camerawork + slow-motion tempo shift or palette-inverted
pocket dimension.
35-45s [act name]: final collision + resolution into a slow wide establishing freeze.

[SFX & music sync design]
Timeline of key diegetic foley, slow-motion silence-drop nodes, score instrumentation and
closing resonance; state explicitly if no-dialogue pure combat; for spoken lines, note voice
character and ultra-short phrasing separately.
```

In eco multi-reference mode, rewrite the second segment as a reference binding declaration:
"@Image1 = hero (visual description) … @Image2 = rival … @Image3 = scene" — bindings first,
visual lock descriptions unchanged.

**Worked example** (original ninja duel, 30 s three-act compression, zero proper nouns
throughout; shown in English — the Chinese version uses the 【】 headers verbatim):

```text
[Core art style & clarity specs]
30 seconds, 16:9 widescreen, 1080P, top-tier theatrical pure-2D high-framerate Eastern ninja
action animation. Crisp and translucent throughout: a cloudless clear moonlit night, no rain,
no fog, no stray water vapor; razor-sharp dark hand-drawn line work, pure cel-shaded light and
shadow, silky continuous high-speed afterimages on body techniques. Bold color contrast: deep
blue moonlit sky, silver-white moon, warm yellow street lanterns, searing gold flash trails,
brilliant cyan spinning wind sphere. Strictly locked to pure 2D hand-drawn cel texture; no 3D
modeling or photoreal CG. No dialogue, no subtitles, no watermark.

[First-frame composition, scene & character lock]
First frame: low-angle worm's-eye view, a blond ninja standing alone at the highest point of a
dark traditional tiled roof, backed by the clear full moon, coat hem whipping.
Scene: an ancient Eastern ninja village on a clear moonlit night — foreground of staggered dark
tiled roofs and wooden turrets, crisscrossing black utility poles and overhead wires, below a
wide flagstone street dotted with warm wooden lanterns; four giant carved faces sit side by
side on the distant cliff.
Character 1 (hero): a lean athletic young man, bright gold short choppy hair, blue eyes,
wearing a dark metal headband with a horizontal scratch across the plate; dark blue fitted
shinobi suit under a pure-white high-collar long coat with fierce crimson flame embroidery on
the hem, holding a triple-edged sharp metal kunai with white talisman paper cords wound around
the grip.
Character 2 (rival, breaks into frame at 4s): tall and sinister, a hooded loose full-black
robe, an orange single-hole mask covered in dark patterns, a crimson light flickering inside
the right eye hole, dragging two heavy pitch-black long iron chains from both wrists.

[30s three-act camera & choreography]
0-4s [Solo reveal · ambush entry]: continuing the first frame, the camera tracks low along the
tiles as the hero sprints the roof ridge; at 4s a cyan lightning bolt tears into frame and the
orange-masked robed rival crashes down onto the tiles trailing twin chains, roof tiles
exploding into the air, cutting to mutual strikes on frame zero.
4-16s [Chain versus teleport exchange]: Dutch-angle tracking as the rival whips both chains
like black serpents sweeping the roofline; each time a chain tip nears the hero's coat, he
vanishes in a searing gold lightning afterimage — hard whip-cuts to the utility-pole tops or
midair beside the kunai, three camera positions flashing within one second; intercut an
extreme wide fisheye close-up of the mask's right eye hole — the crimson iris suddenly
rotating, background switched to pure deep-blue night sky.
16-30s [Cyan wind sphere · slow-motion freeze]: the two sprint head-on down the flagstone
street, the hero's palm gathering a brilliant cyan wind sphere with white-blue spinning
airflow inside; the camera hard-cuts to kunai-locked POV rocketing forward; the instant before
contact enters 3 seconds of bullet time — a cinematic slow orbit tracking past both fighters,
wind-sphere light dust and talisman cords trembling visibly in slow motion; time snaps back,
wind pressure rolls outward down the street on all four sides, the rival skidding backward
several meters before steadying on one knee; resolve into a rising aerial wide: the hero stands
on the roof ridge reverse-sheathing his kunai, the cliff faces and the bright moon standing
silent behind him, coat hem in the wind, freeze-frame ending.

[SFX & music sync design]
Crisp sprinting footsteps on tiles, heavy iron chains whistling and clattering through air and
across tiles, a piercing "shing—ding!" high-frequency sting on every gold teleport, the
high-speed air screech of the wind sphere gathering; the instant slow motion begins, all noise
drops away to a low heartbeat and slow wind, then a low-frequency wind-pressure boom on the
snap-back; score of racing shamisen, urgent taiko and burning electric guitar, hitting every
flash-cut and tempo-shift node, closing on night breeze and a quiet flute.
```

Combat-segment writing demo (one act showing the "three frames + receiver three states +
terminology + sound offset" combination; original scene):

> 14-20s [Close-pressure · receiver three states]: medium shot · 30° from the side · fast
> lateral tracking following the monk's staff. The assassin's right dagger thrusts at the
> throat; the monk crosses his staff to parry — at contact, insert a 0.2 s black-and-white
> impact frame (Impact Frame); on the return to color the blocking arm's muscles compress
> taut and the monk's feet grind into the bamboo litter without retreating (Brace); the
> assassin twists his wrist into a three-strike combo, speed lines raking the frame along each
> thrust, the monk's knee bending lower inch by inch, heel prying up half a bamboo shell
> (Strain); the fourth thrust lands with full body weight, the monk releases the staff and
> rolls with the force, the staff pinning into the bamboo trunk and trembling, and the monk
> scoops a handful of bamboo litter to fling at the assassin's face (Break → counter). The
> muffled thud of the blocked strike lands half a beat behind the picture; the bamboo shell
> crack lands stacked on the second thrust.

**Pre-delivery self-check**:

- Characters and their number, key props, setting, causal chain, and outcome match the user's
  intent; subjects, shot sizes, styles, and colors the user stated were not overridden.
- Zero proper nouns (series, character, organization, technique, canon place names — including
  negated mentions); no "city/campus/subway/high-rise + explode/blast/bombard/strike"
  co-occurrence.
- Reference strategy matches the model's capability: eco split binding, preview same-ratio
  composite, pure-t2v opening hook; solo-reveal or standoff opening holds.
- Dry climate by default, locked as "no rain, no fog, no water-vapor haze"; scene carries a
  landmark anchor matching the characters' world.
- Style segment carries the hard lock and negative constraint; declares no subtitles, no
  watermark, and the dialogue state.
- Acts split proportionally to duration with clear progression; at least the applicable subset
  of {alternating camera moves, smears or impact frames, a slow-motion tempo-shift node,
  sound-picture sync}; fine close-ups get clean backgrounds.
- The director's three questions have answers; detail allocation obeys "three written-out shot
  types + delegate the process".
- Animated fights: decisive contacts written as three frames; receiver three states complete
  and rolling damage persists; sakuga terms bilingual; the reversal spends capital earned
  earlier — no comeback from nothing.
- The SFX & music segment is complete and states the dialogue status.

## Generation path (oxwai commands)

**Flow: resolve model → quote stage (询价, both twins, both resolutions) → one confirmation
round → 480p draft first → user confirms the bones → 1080p final.**
Long videos are expensive: unless the user says "go straight to final" or "don't ask", the
first submission defaults to a 480p draft with the quoted 480p/1080p figures shown together;
on the draft, verify three things — no janky frames entering motion at the open, the mid-film
slow-motion tempo feels right, and the style never drifts to 3D.

```bash
# 1. Resolve the model + verify the contract (never write ids from memory)
node scripts/oxwai.mjs models | grep -i kling

# 2. Quote stage (询价) — one batched call prices both twins; label every figure an estimate
node scripts/oxwai.mjs estimate -m kling-4.5-eco,kling-v4.5-preview -p resolution=480p -p duration=45
node scripts/oxwai.mjs estimate -m kling-4.5-eco,kling-v4.5-preview -p resolution=1080p -p duration=45

# 3a. Eco pure text-to-video (pass the compiled four-segment prompt whole)
node scripts/oxwai.mjs task -m kling-4.5-eco \
  -p prompt="$(cat prompt.txt)" -p mode=t2v \
  -p resolution=480p -p duration=45 -p aspect_ratio=16:9 --dry-run
# Drop --dry-run to submit for real; if the prompt contains double quotes, pass it via
# --params-json instead so shell expansion cannot break the quoting

# 3b. Eco multi-image all-round reference (bind characters/scene as separate images;
#     convert local files to base64 data URLs first)
node scripts/oxwai.mjs task -m kling-4.5-eco \
  --params-json '{"mode":"reference","reference_image_urls":["https://.../hero.png","https://.../rival.png","https://.../village.png"],"prompt":"@Image1=hero ... @Image2=rival ... @Image3=scene ... (four segments)","resolution":"480p","duration":45}' --dry-run

# 3c. Preview single-first-frame i2v (aspect ratio follows the frame; do not pass aspect_ratio)
node scripts/oxwai.mjs task -m kling-v4.5-preview \
  -p first_frame_url=https://.../frame.jpg -p mode=i2v \
  -p prompt="..." -p resolution=480p -p duration=45 --dry-run
```

Notes:

- Always `--dry-run` first: it validates the params contract, mode, and command form (`task`,
  not `gen`) with no billable call.
- **Optional spend cap**: eco submissions accept `--max-credits <n>` (task route only) —
  channels priced above the cap are excluded, so the run either stays inside the budget or
  fails at submit instead of billing more than accepted. Pre-check it with
  `estimate -m kling-4.5-eco -p ... --max-credits <n>`; if the estimate errors, the cap is too
  low for those params.
- Local reference images: read the file → base64 → pass as a data URL (keep the size sane; eco
  takes at most 6 reference images).
- Video generation is an async task measured in minutes; `task` polls and downloads
  automatically, and prints a `poll --task-id` resume command on timeout — the task is not lost
  and is never billed twice.
- Prompt length: the catalog states no cap; on an opaque 400, materially compress the prompt
  (trim in-act detail inside the four segments) rather than burning money probing the exact limit.

## Testing and rejection triage

- **Low-cost test path**: run 1-2 drafts at 480p to validate the core beats; once the bones are
  confirmed, switch to 1080p for the final.
- **Three-step triage on repeated rejection** (when the user asks for help with refusals):
  1. **Check the reference/first-frame image first**: if fully de-sensitized text is still
     rejected instantly → clear the reference images and test pure text-to-video once; if that
     passes, the reference image itself resembles the original's art style and tripped the
     image-side review — tweak the reference's composition or costume details.
  2. **Run a minimal probe**: an 80-100 word (or ~60-word English) fully original, innocuous
     short prompt to confirm the channel works.
  3. **Hunt co-occurrence or switch languages**: a long prompt hiding "city / rail transit +
     explode / blast / bombard / strike" combinations gets the whole segment rejected — binary
     search by deleting half the prompt to locate the offending act, or translate the
     de-sensitized storyboard into the other language (the Chinese and English channels differ
     in tolerance; the English channel is generally looser with action vocabulary).
