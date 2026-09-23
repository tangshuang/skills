---
name: seed-audio-long-story-workflow
description:
  基于 seed-audio 的长复合音频分段生成工作流。当使用 seed-audio 生成长音频（人声对话/旁白 + 背景音乐 + 环境音效 + 音效的混合场景）时，如果预计时长超过 seed-audio 单次生成稳定上限（通常 2 分钟以上），或单次调用连续返回 service error / 超时，或脚本本身带分节时间轴，使用本 SKILL。覆盖从音频规模评估、场景拆分、T2A/A2A/I2A 模式判定、逐段 seed-audio 调用、格式统一到 ffmpeg 无损拼接与最终验证的完整流水线。适用于短视频口播配乐、播客片头片尾+正文、有声书章节（含环境音）、课程讲解（含背景音乐）、企业宣传片配音配乐、短剧片段音频等长复合音频生成场景。
  触发词：seed-audio、长音频生成、复合音频生成、长口播生成、有声书生成。
---

# 基于 seed-audio 的长复合音频分段生成工作流

把一段超过 seed-audio 单次生成稳定上限的长复合音频（人声 + 音乐 + 音效的混合场景），按时间/场景边界拆成若干段、逐段调用 seed-audio 生成、再无损拼接为完整音频的标准工作流。

本 SKILL **完全基于 seed-audio**：所有分段音频都通过 seed-audio HTTP API（`POST https://openspeech.bytedance.com/api/v3/tts/create`，model=`seed-audio-1.0`）生成。支持三种生成模式：

| 模式 | 含义 | 参考资源 |
|---|---|---|
| T2A | Text-to-Audio，纯文本描述生成 | 无参考资源 |
| A2A | Audio-to-Audio，带参考音频指定音色/风格 | 最多 3 条参考音频 URL |
| I2A | Image-to-Audio，带参考图片生成音频 | 最多 1 张参考图片 URL |

## seed-audio 调用方式

### 三种模式

| 模式 | 判定条件 | Agent 环境内工具 | API 调用参数 |
|---|---|---|---|
| T2A | 无任何参考资源 | `text_to_audio_plus` | 不传 references |
| A2A | 有参考音频（`@音频N` 等指代） | `audio_to_audio_plus` | `references: [{"audio_url": "..."}]` |
| I2A | 有参考图片（用户上传图片作为氛围/场景参考） | 用脚本调用 API | `references: [{"image_url": "..."}]` |

**互斥规则**：I2A 不能与 A2A 混用——图片参考和音频参考不能同时传入。

### 调用API生成音频获取URL

用 [scripts/generate_segment.py](scripts/generate_segment.py) 通过 HTTP API 调用，环境变量 `SEED_AUDIO_API_KEY` 鉴权。详见 Step 4 的命令行示例。

## 核心原则

- **先评估，再决定是否拆**：不是所有音频都要分段。短音频（<90 秒）一次性生成即可，不要为了拆而拆。
- **按场景边界拆，不按时间硬切**：拆分点必须落在音乐段落转换、场景切换、人声段落自然转换处，绝不能在一句话中间、一段音乐中间、一个音效事件中间断开。
- **场景描述每段必带**：每一段 prompt 的开头都要重复同一套全局设定（人声角色、背景音乐风格、环境音基调、整体氛围），确保所有分段听起来是同一个场景。
- **先测服务，再批量跑**：遇到连续 service error 时，先用一个极短 prompt 探活，确认服务可用后再批量生成。
- **拼接前先对齐格式**：所有分段的采样率、声道数、编码格式必须一致，否则 ffmpeg concat 会产生爆音、变速或音乐断层。
- **原样保留用户描述**：seed-audio 的核心原则是不篡改用户描述。分段时只做拆分和格式归一化，不改写台词、不润色语气、不补充用户没说的细节。

## 模式判定（T2A / A2A / I2A）

分段前必须先判定走哪种模式：

| 模式 | 判定条件 |
|---|---|
| T2A | 描述中**没有任何参考资源**（无参考音频、无参考图片、无音色 ID） |
| A2A | 描述中**有参考音频指代**（`@音频N`、「参考音频 1」「第一个音频」「附件 1」、用文件名引用等） |
| I2A | 用户**提供了参考图片**（上传图片文件、粘贴图片 URL、说"参考这张图"等），且未提供参考音频 |

判定流程：
1. 先扫一遍是否有参考音频指代 → 有则走 A2A。
2. 没有参考音频，但用户提供了图片 → 走 I2A。
3. 都没有 → 走 T2A。

**互斥检查**：如果用户同时提供了参考音频和参考图片，向用户确认用哪一种（API 不支持同时传入）。通常建议：
- 需要固定音色 → 用 A2A
- 需要匹配画面氛围/场景 → 用 I2A

### T2A 模式的分段特殊规则（人声一致性）

T2A 模式下，如果音频中需要包含人物的声音，为了确保多段之间人物声音一致，必须采用「首段定音色、后续走 A2A」的串行流程：

1. **先生成第一段**：用 T2A 模式正常生成第一段（`text_to_audio_plus` 或脚本不传 `--audio-refs`）。
2. **用第一段作为参考生成后续片段**：从第二段开始切换为 A2A 模式，把第一段（或从中裁剪出的片段）作为参考音频传入——脚本调用传 `--audio-refs`，Agent 环境调用 `audio_to_audio_plus`，prompt 中人物声音用 `@音频1` 标记——确保后续片段中人物声音与第一段一致。
3. **参考音频限制**：单条参考音频时长 ≦ 30 秒、大小 ≦ 10 MB。第一段生成结果通常超过 30 秒，超出限制时必须先用 ffmpeg 从中切分出符合限制的片段，再作为参考音频。
4. **切分时选有人声的一段**：如果第一段开头有明显的人物说话延迟（人声出现前有较长的前奏/环境音/静默），要根据生成第一段时提供的 prompt 判断人声出现的大致位置和应该裁剪哪一段，选择**有人声**的一段进行裁剪，再作为参考音频；不要拿纯音乐/纯环境音片段当参考。

### A2A 模式的分段特殊规则

- **每段都要带完整的 `@音频N` 标记和 URL 列表**：每一段生成都必须传入相同的参考音频 URL，确保所有分段的角色音色一致。
- **`@音频N` 编号跨段一致**：段 1 中 `@音频1` 是某个角色，段 2 中 `@音频1` 也必须是同一个角色。不要跨段重新编号。
- **参考音频 URL 不重复传入**：同一段 prompt 中同一个 `@音频N` 可以多次引用，但 references 中只出现一次。
- **最多 3 个参考音频**：单条 <= 30 秒、<= 10MB，支持 wav/mp3/pcm/ogg_opus。超过 3 条需向用户确认只保留前 3 个。

### I2A 模式的分段特殊规则

- **每段都要传相同的图片 URL**：所有分段都传入同一张参考图片，确保场景氛围一致。
- **prompt 中不需要 @图片N 标记**：图片参考是全局氛围/场景参考，不需要在台词中显式引用。prompt 中只写人声台词和场景描述。
- **图片约束**：最多 1 张，<= 10MB，支持 jpeg/png/webp。
- **不能与音频参考混用**：I2A 和 A2A 互斥，不能同一段同时传图片和音频参考。
- **图片能影响什么**：图片主要影响整体氛围、场景质感、音乐风格倾向，不直接决定人声台词。台词仍由 prompt 文本控制。

详细的 T2A/A2A/I2A prompt 规则见 [references/seed-audio-prompt-rules.md](references/seed-audio-prompt-rules.md)。

## 流水线（7 步）

### Step 1：评估音频规模，决定是否分段

估算方法：
- 如果用户已给出明确总时长（如"约 3 分 38 秒"），以此为准。
- 如果只有脚本，统计需要朗读的汉字总字数，按语速估算人声部分时长：中文正常语速约 220–280 字/分钟，短视频口播偏快可按 280–320 字/分钟。
- 复合音频还要加上纯音乐/纯音效段落的时长（如果脚本中有标注）。

决策阈值：
- **预估 ≤ 90 秒**：一次性调用 seed-audio 生成，不分段。
- **预估 90–180 秒**：可尝试一次性生成；若返回 service error 或结果明显截断，立即转分段方案。
- **预估 > 180 秒**：直接走分段方案，不要赌单次成功。

### Step 2：按场景边界拆分音频脚本

拆分规则：
1. **以用户脚本中的分节为天然边界**：如果用户已按"段 1 / 段 2 / 段 3"或时间轴分节，直接以节为单位；节内内容过长（>90 秒）再二次拆分。
2. **每个分段保持场景完整**：一个分段 = 一个完整的音频场景单元（如"老周的故事"整段在一起，包含旁白+背景音乐+环境音，不拆成开头+经过+结尾）。
3. **控制单段目标时长在 30–90 秒**：过长（>90 秒）容易触发服务错误，过短（<20 秒）场景一致性容易漂移。
4. **拆分点选在音乐/场景转换处**：如果有背景音乐，拆分点选在音乐段落转换、间奏、或人声停顿处；不要在音乐旋律中间断开。
5. **段间过渡在 prompt 中标注**：拆分点处写"段间自然过渡"或"背景音乐延续"，让模型自己处理衔接感，不要把过渡当成独立段落单独生成。

典型拆分示例（3 分 38 秒口播配乐）：
- 段 A：开场暴论 + 人设预告（约 25 秒，背景音乐渐入）
- 段 B：老周的故事（约 45 秒，背景音乐持续）
- 段 C：历史发牌（约 30 秒，背景音乐节奏加快）
- 段 D：能力平权 + 谜底揭晓（约 80 秒，背景音乐推向高潮）
- 段 E：落地三步 + 收尾（约 40 秒，背景音乐渐弱）

### Step 3：为每段构造统一的复合音频 prompt

**T2A 模式的 prompt 结构**：

```
[全局场景设定，每段逐字重复]：
- 人声：[角色描述]
- 背景音乐：[音乐风格、情绪、音量]
- 环境音：[环境背景声]
- 整体氛围：[整体情绪基调]

[该段第 1 个声音事件的描述]："具体内容。"
[该段第 2 个声音事件的描述]："具体内容。"
...
```

**A2A 模式的 prompt 结构**（角色描述中带 `@音频N`）：

```
[全局场景设定，每段逐字重复]：
- 人声：角色 A（@音频1，音色特征简述）、角色 B（@音频2，音色特征简述）
- 背景音乐：[音乐风格、情绪、音量]
- 环境音：[环境背景声]
- 整体氛围：[整体情绪基调]

[角色 A 的台词]："具体内容。"
[角色 B 的台词]："具体内容。"
...
```

**I2A 模式的 prompt 结构**（与 T2A 相同，图片通过参数传入）：

```
[全局场景设定，每段逐字重复]：
- 人声：[角色描述]
- 背景音乐：[音乐风格、情绪、音量]
- 环境音：[环境背景声]
- 整体氛围：[整体情绪基调，与参考图片氛围一致]

[该段第 1 个声音事件的描述]："具体内容。"
...
```

I2A 模式的额外要点：
- prompt 中**不需要**写"参考图片中的氛围"之类的话，图片通过 API 参数传入，模型会自动感知。
- 全局场景设定中的"整体氛围"应与参考图片的视觉氛围保持一致（如图片是雨夜街道，氛围就写"沉静、略带忧伤"）。
- 人声和台词的描述方式与 T2A 完全相同。

关键要点（三种模式通用）：
- **全局场景设定块**：从用户脚本中提取全局设定，写成一段完整描述，每段开头逐字重复。
- **人声部分**：保留角色设定和语气指示，把脚本中标注的语气直接放在对应台词前面。
- **音乐部分**：标注清楚音乐风格、情绪、音量大小。
- **环境音/音效部分**：标注清楚环境声和音效事件。
- **去掉非音频内容**：画面描述、镜头运动、字幕弹出时机等全部删掉。
- **剥离意图前缀**：去掉"给我生成一段音频""按照以下要求"等与音频内容无关的前缀。

详细的 prompt 写法模板和反例见 [references/script-transform.md](references/script-transform.md)。
seed-audio 专属的 T2A/A2A/I2A prompt 规则见 [references/seed-audio-prompt-rules.md](references/seed-audio-prompt-rules.md)。

### Step 4：逐段调用 seed-audio 生成，记录每段文件

执行规则：
- **逐段串行生成**：每段生成成功后，再开始下一段。不要并行，避免服务限流。
- **服务错误应对**：
  - 第一次失败：等待 5–10 秒后原样重试一次。
  - 第二次失败：等待 10 秒后，把 prompt 精简（去掉冗余修饰，保留核心场景+内容）再试。
  - 第三次仍失败：用一个极短 prompt 探活。如果短 prompt 成功，说明是当前段太长或内容触发问题，进一步把该段拆成两半；如果短 prompt 也失败，说明服务整体不可用，等待更长时间后再试。
- **记录每段结果**：把每段对应的音频文件按顺序记下来（seg1.wav, seg2.wav, ... segN.wav），拼接阶段按此顺序使用。

#### 调用方式 A：在 Agent 环境内（直接调用工具）

如果当前环境提供了 seed-audio 的内置工具：

- **T2A 模式**：调用 `text_to_audio_plus`，传入构造好的 prompt（不传 duration）。工具返回音频 URL。
- **A2A 模式**：调用 `audio_to_audio_plus`，传入构造好的 prompt 和 `audio_reference_url_list`（每段都传相同的参考音频 URL 列表，不传 duration）。工具返回音频 URL。
- **I2A 模式**：Agent 环境内的工具可能不直接支持图片参考。如果不支持，把图片中的视觉氛围关键词提取出来，写进 prompt 的"整体氛围"和"背景音乐"描述中，按 T2A 模式生成。
- 拿到 URL 后用 `curl -L -o segN.wav "URL"` 下载到本地。

#### 调用方式 B：脱离 Agent 环境（用脚本调用 API）

用 [scripts/generate_segment.py](scripts/generate_segment.py) 通过 HTTP API 调用 seed-audio。

**前置准备**：
```bash
# 设置 API Key（只需设置一次，从火山引擎控制台获取）
export SEED_AUDIO_API_KEY="your-api-key"

# 如果 API 地址不是默认值，也设置：
export SEED_AUDIO_BASE_URL="https://openspeech.bytedance.com"
```

**T2A 模式**：
```bash
python3 scripts/generate_segment.py --prompt seg1_prompt.txt --output seg1.wav
```

**A2A 模式（带参考音频）**：
```bash
python3 scripts/generate_segment.py \
    --prompt seg1_prompt.txt --output seg1.wav \
    --audio-refs "https://example.com/voice_ref.wav"
```

**指定音色 ID**：
```bash
python3 scripts/generate_segment.py \
    --prompt seg1_prompt.txt --output seg1.wav \
    --speaker "S_xxxxxxxx"
```

**I2A 模式（带参考图片）**：
```bash
python3 scripts/generate_segment.py \
    --prompt seg1_prompt.txt --output seg1.wav \
    --image-ref "https://example.com/scene.jpg"
```

脚本会自动完成：调用 API → 解析响应 → 下载/解码音频 → 保存到本地。

### Step 5：下载全部分段，检查格式一致性

把所有分段下载到同一个临时目录，然后用 ffprobe 逐一检查：

```bash
for f in seg*.wav; do
  echo "=== $f ==="
  ffprobe -v error -show_entries stream=codec_name,sample_rate,channels,duration -of default=noprint_wrappers=1 "$f"
done
```

必须一致的字段：
- `codec_name`（编码，如 pcm_s16le）
- `sample_rate`（采样率，如 40000 或 44100）
- `channels`（声道数，通常 2）

如果不一致，需要用 ffmpeg 重新转码对齐（详见 [references/concat-workflow.md](references/concat-workflow.md)）。

### Step 6：用 ffmpeg concat 无损拼接

当所有分段格式一致时，用 concat demuxer 无损拼接：

```bash
# 1. 写拼接清单（注意顺序）
printf "file 'seg1.wav'\nfile 'seg2.wav'\nfile 'seg3.wav'\n" > concat_list.txt

# 2. 无损拼接（-c copy，不重新编码）
ffmpeg -y -f concat -safe 0 -i concat_list.txt -c copy output.wav
```

如果拼接时出现 `Packet corrupt` 警告但最终输出文件时长合理、能正常播放，可以忽略；若出现爆音、音乐断层或时长不对，改用重新编码拼接（详见 references）。

### Step 7：验证最终音频

拼接完成后必须验证：

```bash
ffprobe -v error -show_entries format=duration,size,bit_rate \
  -show_entries stream=sample_rate,channels,codec_name \
  -of default=noprint_wrappers=1 output.wav
```

验证项：
- **总时长**是否接近预估时长（允许 ±15% 偏差）。
- **格式参数**是否与分段一致。
- **文件大小**是否合理（WAV 格式约为 采样率 × 声道数 × 2 字节 × 时长）。
- 如果条件允许，实际播放开头、中间、结尾各 5 秒，确认没有截断、爆音、音色突变、音乐断层。

## 常见坑与应对

| 现象 | 原因 | 应对 |
|---|---|---|
| 连续 2–3 次 service error | prompt 过长或服务限流 | 先短 prompt 探活；把当前段再拆小；等待 10 秒重试 |
| 各段人声听起来像不同人 | 每段角色描述不一致或缺失 | 每段 prompt 开头逐字复制同一套角色描述块 |
| 各段背景音乐风格不统一 | 每段音乐描述不一致或缺失 | 每段 prompt 开头逐字复制同一套背景音乐描述 |
| A2A 模式下各段音色漂移 | 某段没传参考音频 URL | A2A 模式下每段都必须传完整的参考音频 URL 列表 |
| A2A 模式下 `@音频N` 编号错乱 | 跨段重新编号 | 段 1 和段 2 的 `@音频1` 必须是同一个角色 |
| I2A 模式下各段氛围不一致 | 某段没传图片 URL | I2A 模式下每段都必须传相同的图片 URL |
| I2A 模式下氛围与图片不符 | prompt 中氛围描述与图片视觉氛围矛盾 | 让 prompt 中的"整体氛围"与图片视觉氛围保持一致 |
| 同时传了图片和音频参考报错 | API 不支持混用 | 向用户确认用 A2A 还是 I2A，二选一 |
| 拼接后某段突然变快/变慢 | 各段采样率不一致 | 用 ffmpeg 统一转码到相同采样率后再拼接 |
| 拼接处音乐断层/不连续 | 拆分点选在音乐旋律中间 | 拆分点选在音乐段落转换处；每段都标注"背景音乐延续" |
| 拼接处有明显"咔"声 | 段边界没留过渡，或格式不对齐 | 在 prompt 中明确"段间自然过渡"；确认采样率一致 |
| 最终总时长比预估短很多 | 某段被静默截断 | 检查每段时长是否合理；重新生成偏短的段 |
| 某段氛围完全不对 | 氛围指示写得太抽象 | 把抽象词换成具体声音描述（见 references） |

## 完整示例

参考 [examples/](examples/) 目录中的完整工作示例：

- [examples/example-01-口播配乐.md](examples/example-01-口播配乐.md)：纯旁白 + 背景音乐的长口播分段生成全流程（T2A 模式）
- [examples/example-02-多角色对话.md](examples/example-02-多角色对话.md)：多角色对话 + 环境音的分段生成全流程（T2A 模式）
- [examples/example-03-A2A参考音色.md](examples/example-03-A2A参考音色.md)：带参考音频（A2A 模式）的分段生成全流程

## 详细参考

- [scripts/generate_segment.py](scripts/generate_segment.py)：脱离 Agent 环境后，通过 HTTP API 调用 seed-audio 的单段生成脚本。用环境变量 `SEED_AUDIO_API_KEY` 鉴权，支持 T2A、A2A、I2A 三种模式。
- [references/seed-audio-prompt-rules.md](references/seed-audio-prompt-rules.md)：seed-audio 专属的 T2A/A2A/I2A prompt 规则、意图前缀剥离、@音频N 归一化、原样保留原则。
- [references/voice-list.md](references/voice-list.md)：官方音色（speaker）精选列表，按场景分类，含常用音色 ID 和选用建议。
- [references/script-transform.md](references/script-transform.md)：音频脚本→复合音频 prompt 的转化技巧，含全局场景设定模板、人声/音乐/环境音/音效的描述写法、常见反例。
- [references/concat-workflow.md](references/concat-workflow.md)：ffmpeg 拼接的完整命令集，含格式对齐、重新编码拼接、背景音乐连续卡跳处理、故障排查。
