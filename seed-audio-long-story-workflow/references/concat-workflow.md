# 分段音频拼接技术细节

用 ffmpeg 把多段 seed-audio 生成的复合音频（人声 + 音乐 + 音效）拼接成完整文件的完整命令集。

## 目录

1. [快速检查格式](#快速检查格式)
2. [无损拼接（格式一致时）](#无损拼接格式一致时)
3. [格式不一致时的对齐方法](#格式不一致时的对齐方法)
4. [重新编码拼接（无损拼接失败时）](#重新编码拼接无损拼接失败时)
5. [背景音乐连续时的拼接卡跳问题](#背景音乐连续时的拼接卡跳问题)
6. [常见问题排查](#常见问题排查)
7. [最终验证清单](#最终验证清单)

---

## 快速检查格式

拼接前必须确认所有分段的格式参数一致：

```bash
for f in seg*.wav; do
  echo "=== $f ==="
  ffprobe -v error \
    -show_entries stream=codec_name,sample_rate,channels,duration \
    -of default=noprint_wrappers=1 "$f"
done
```

### 必须一致的字段

| 字段 | 含义 | 常见值 |
|---|---|---|
| `codec_name` | 音频编码 | `pcm_s16le`（WAV 无损）、`mp3`、`aac` |
| `sample_rate` | 采样率 | `40000`、`44100`、`48000` |
| `channels` | 声道数 | `2`（立体声）、`1`（单声道） |

任何一个字段不一致，都不能直接用 `-c copy` 无损拼接。

---

## 无损拼接（格式一致时）

当所有分段的 codec_name、sample_rate、channels 完全一致时，使用 concat demuxer 无损拼接，速度最快，不损失音质。

### 步骤

```bash
# 1. 创建拼接清单文件（注意按顺序列出）
printf "file 'seg1.wav'\nfile 'seg2.wav'\nfile 'seg3.wav'\nfile 'seg4.wav'\nfile 'seg5.wav'\n" > concat_list.txt

# 2. 无损拼接
ffmpeg -y -f concat -safe 0 -i concat_list.txt -c copy output.wav
```

### 参数说明

- `-f concat`：使用 concat demuxer 模式
- `-safe 0`：允许使用相对路径
- `-i concat_list.txt`：输入清单文件
- `-c copy`：直接复制音频流，不重新编码（无损、快速）

### 输出大小估算

WAV 无损文件大小 ≈ `sample_rate × channels × 2 × duration`

例如：40000 Hz × 2 声道 × 2 字节 × 260 秒 ≈ 41.6 MB

---

## 格式不一致时的对齐方法

如果各分段的采样率或声道数不一致，先把所有分段统一转码到相同格式，再拼接。

### 统一转码到标准格式

```bash
# 把所有分段统一转为 44100 Hz / 双声道 / PCM 16-bit
mkdir -p normalized
for f in seg*.wav; do
  ffmpeg -y -i "$f" \
    -ar 44100 \
    -ac 2 \
    -c:a pcm_s16le \
    "normalized/$f"
done
```

参数说明：
- `-ar 44100`：设置采样率为 44100 Hz
- `-ac 2`：设置为双声道
- `-c:a pcm_s16le`：PCM 16-bit 编码

然后对 normalized 目录下的文件执行无损拼接。

---

## 重新编码拼接（无损拼接失败时）

如果无损拼接出现爆音、变速、或 `Packet corrupt` 警告导致输出异常，改用重新编码拼接：

```bash
ffmpeg -y -f concat -safe 0 -i concat_list.txt \
  -ar 44100 \
  -ac 2 \
  -c:a pcm_s16le \
  output.wav
```

这会对所有分段重新编码，速度比 `-c copy` 慢，但能解决格式不对齐导致的问题。

### 导出为 MP3（体积更小）

如果需要交付 MP3 格式：

```bash
ffmpeg -y -f concat -safe 0 -i concat_list.txt \
  -codec:a libmp3lame \
  -b:a 192k \
  output.mp3
```

`-b:a 192k` 是推荐的口播/旁白音频比特率，音质足够且体积小。

---

## 背景音乐连续时的拼接卡跳问题

### 问题描述

当音频中包含连续播放的背景音乐时，直接拼接各分段会出现背景音乐"卡一下"的情况——听起来像是音乐突然跳了一个拍子、换了一个乐句、或停顿了一下。

### 根本原因

seed-audio 每次生成都是独立的：
- 段 N 的结尾：音乐在某个不自然的位置被截断
- 段 N+1 的开头：音乐从一个新的乐句/段落重新开始

两段之间没有音乐的连续性，直接拼接就会产生"跳帧"感。这不是格式问题，而是音乐本身的连续性问题。

### 方案 1：拆分点选在音乐自然停顿处（预防，最简单）

在 Step 2 拆分时，主动把拆分点选在以下位置：
- 乐句结束处（旋律完整收束）
- 间奏/留白处（人声较长停顿）
- 人声重读前后的自然呼吸点

这样即使每段音乐是独立生成的，拼接处也恰好是音乐"应该停一下"的位置，听感上不明显。

**适用场景**：背景音乐不复杂、拆分点恰好能落在自然停顿处。

### 方案 2：拼接处加交叉淡化（crossfade，轻量修复）

在拼接点加 0.5–1 秒的交叉淡化，让段 N 的结尾和段 N+1 的开头平滑重叠：

```bash
# 假设 seg1 时长为 D1 秒，交叉淡化时长 X 秒（推荐 0.5-1 秒）
# 用 acrossfade 滤镜把两段做交叉淡化
ffmpeg -y -i seg1.wav -i seg2.wav \
  -filter_complex "[0:a][1:a]acrossfade=d=1:c1=tri:c2=tri[a]" \
  -map "[a]" seg12.wav
```

多段连续 crossfade（3 段示例）：

```bash
ffmpeg -y \
  -i seg1.wav -i seg2.wav -i seg3.wav \
  -filter_complex "
    [0:a][1:a]acrossfade=d=1:c1=tri:c2=tri[m1];
    [m1][2:a]acrossfade=d=1:c1=tri:c2=tri[a]
  " \
  -map "[a]" output.wav
```

参数说明：
- `d=1`：交叉淡化时长 1 秒（根据需要调整，通常 0.5–1.5 秒）
- `c1=tri:c2=tri`：三角形淡化曲线（两端平滑衰减）

**注意**：crossfade 会让总时长减少 `(N-1) × 交叉时长`（N 为段数），因为重叠部分被压缩了。如果需要严格保持总时长，需在生成阶段让每段比目标略长。

**适用场景**：背景音乐风格统一、卡跳感不严重。

### 方案 3：人声和音乐分离生成再混音（最专业，效果最好）

把人声和背景音乐分开生成，最后用 ffmpeg 混音：

1. **人声分段生成**：按原方案分段生成纯人声（不含背景音乐），拼接成完整人声轨。
2. **背景音乐一次性生成**：单独生成一条完整长度的背景音乐（如果太长也分段，但音乐连续性问题在同风格音乐间相对容易接受）。
3. **混音**：把人声轨和背景音乐轨混合，背景音乐音量压低：

```bash
ffmpeg -y \
  -i voice_full.wav \
  -i bgm_full.wav \
  -filter_complex "[1:a]volume=0.3[bgm];[0:a][bgm]amix=inputs=2:duration=first[a]" \
  -map "[a]" output.wav
```

参数说明：
- `volume=0.3`：背景音乐音量降到人声的 30%（根据需要调整）
- `amix=inputs=2:duration=first`：以人声轨时长为准，背景音乐长度不够时自动截断

**适用场景**：对音乐连续性要求高、卡跳感明显、或背景音乐风格复杂的场景。

### 方案选择建议

| 卡跳严重程度 | 推荐方案 |
|---|---|
| 轻微（仔细听才察觉） | 方案 1：拆分点选在音乐自然停顿处 |
| 中等（正常听能察觉） | 方案 2：crossfade 0.5–1 秒 |
| 严重（明显跳拍/换乐句） | 方案 3：人声+音乐分离生成再混音 |

---

## 常见问题排查

### 问题 1：拼接后总时长明显不对

**症状**：预期 260 秒，拼接后只有 180 秒。

**排查**：
```bash
# 检查每个分段的实际时长
for f in seg*.wav; do
  dur=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$f")
  echo "$f: $dur 秒"
done
```

**原因**：某个分段被静默截断。重新生成该段。

### 问题 2：拼接处有爆音或"咔"声

**原因 A**：各分段采样率不一致 → 先统一转码再拼接。
**原因 B**：段边界没有留呼吸 → 在 prompt 中明确"段间自然停顿"，让模型自己处理句尾呼吸。
**原因 C**：使用了 `-c copy` 但编码参数有细微差异 → 改用重新编码拼接。

### 问题 3：`Packet corrupt` 警告

**症状**：ffmpeg 输出 `Packet corrupt (stream = 0, dts = NOPTS)` 警告。

**判断**：
- 如果最终输出文件时长合理、能正常播放、内容完整 → 忽略警告。
- 如果输出文件时长不对、或有爆音 → 改用重新编码拼接（去掉 `-c copy`）。

### 问题 4：拼接后某段语速变快/变慢

**原因**：该段的采样率与其他段不同。

**排查**：
```bash
ffprobe -v error -show_entries stream=sample_rate -of default=noprint_wrappers=1 segX.wav
```

**解决**：把所有段统一转码到相同采样率。

### 问题 5：背景音乐在拼接处卡跳/跳拍

见上方 [背景音乐连续时的拼接卡跳问题](#背景音乐连续时的拼接卡跳问题)。

---

## 最终验证清单

拼接完成后，逐项检查：

```bash
# 1. 检查总时长和格式
ffprobe -v error \
  -show_entries format=duration,size,bit_rate \
  -show_entries stream=sample_rate,channels,codec_name \
  -of default=noprint_wrappers=1 output.wav
```

### 检查项

- [ ] **总时长**：接近预估时长（允许 ±15% 偏差）
- [ ] **采样率**：与分段一致（或统一转码后的目标值）
- [ ] **声道数**：双声道或单声道（与预期一致）
- [ ] **编码**：pcm_s16le（WAV）或 libmp3lame（MP3）
- [ ] **文件大小**：与时长和格式匹配（WAV 约 10MB/分钟，MP3 192kbps 约 1.4MB/分钟）
- [ ] **人声拼接处**：开头 5 秒、中间 5 秒、结尾 5 秒都正常，无截断、无爆音、音色一致
- [ ] **背景音乐连续性**：仔细听各拼接点，无明显跳拍、换乐句、卡顿

### 播放验证（可选）

如果环境支持播放，用以下命令截取拼接点附近片段试听：

```bash
# 截取前 5 秒
ffmpeg -y -i output.wav -t 5 head_check.wav

# 截取中间 5 秒（假设总时长 260 秒，从 125 秒开始）
ffmpeg -y -i output.wav -ss 125 -t 5 mid_check.wav

# 截取最后 5 秒
ffmpeg -y -i output.wav -sseof -5 -t 5 tail_check.wav
```
