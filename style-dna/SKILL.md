---
name: style-dna
description: 「复刻」是主触发词 —— 用户只要提到复刻某张照片、图片或参考图的风格、感觉、色调、配色、光影、构图、氛围或质感，就加载本技能。典型说法 —— 复刻这张照片、复刻这个图片的风格、复刻它的配色/光影、按参考图复刻一张、用同样的风格/感觉再画一张、风格复刻、DNA 复刻、同款风格、风格提取、提取配色、复刻一个系列；即使没说"风格"二字、只说"复刻一张"也触发。做法是从参考图提取 7 层可量化视觉 DNA（JSON），注入新提示词，出图后数值回检漂移，让新图稳定复刻该风格，适用于图片、视频、图表、界面。Also in English —— replicate the style of this image, style transfer via prompt, extract style or palette from an image, make it look like this。若用户要的是修改原图本身或逐像素复制，走图像编辑技能而不是本技能。
---

# Style DNA —— 风格取证与复刻

## 触发语义

用户说「复刻」并给出参考图时，默认指**复刻视觉风格**（配色、光影、构图、氛围、质感），
走下面的五步闭环；主体内容换成用户给的新内容，没给就自己设计一个并在交付时说明。
「复刻这张图」若指对原图本身的修改或逐像素复制，那是图像编辑（如 agnes-image 的 img2img），不是本技能。

核心信念：**形容词会漂移，结构化数值不会。** 与其在新提示词里堆"高级感、暗黑、金色点缀"，
不如先对参考图做一次"取证"：剥离主体内容，把可量化的视觉风格锁进一个 JSON 文件，
再把这个文件注入任意新提示词。一个文件，适配图片 / 3D / 图表 / 界面 / 视频所有媒介。

闭环五步：**取证 → 校验 → 注入 → 生成 → 回检**。回检发现的漂移改回 DNA，不要在提示词里追加形容词。

## 工作流

### 0. 确认三件事
- 参考图路径（多张同类图：分别取证，只把共性合并进"必须保留"）
- 新内容的主体是什么 —— 这是唯一允许变化的部分
- 目标媒介：image / 3d / chart / ui / video

### 1. 取证 —— 默认自己看图填表（质量最高）

```bash
python3 scripts/sample_colors.py <参考图> --into <风格名>.style.json   # 先建好文件再挂取样数据
python3 scripts/sample_colors.py <参考图> --merge-dist 10      # 面板只比底色浅一点时，分开背景/表面
python3 scripts/sample_colors.py <参考图> --crop 0.44,0.30,0.56,0.38   # 唇色等小面积色局部取样
```

然后 `Read` 参考图 + `Read` `assets/forensic-prompt.txt`，严格按其中的 JSON 结构写
`<风格名>.style.json`。色值、占比、极性、画幅比例**必须用取样结果**，不要目测
（实测目测把哑金估成 #E0A83A、把 4:5 看成 3:4）。写完用 `--into` 挂上「取样数据」——
它是注入时量化约束句和回检目标值的来源。逐字段拿不准时读 `references/field-guide.md`；
**照片 / 人像类参考图必读** `references/photo-portraits.md`（角色映射、量化目标、单段落模板、漂移表）。

脚本路径（可选）：`python3 scripts/extract.py --image <图> --runs 3 -o <风格名>.style.json`
调用 glm-vision 并自动注入取样数据。实测 glm-4v-flash 会套用刻板配色、爱写"适中"，
两次运行只有 8/17 字段一致 —— 把它的输出当初稿，色值与排版必须按取样结果和看图结果订正。
其它来源（如 Gemini）的原始输出可用 `--raw a.txt b.txt` 合并，并得到漂移字段报告。

### 2. 校验

```bash
python3 scripts/validate.py <风格名>.style.json
```

错误（exit 1）必须修：键缺失（缺失即空值 → 显式写 null）、"必须保留"不是 5 条、色值格式错。
警告按需处理：占比之和、强调色 > 15%、色值落入禁用色相、枚举值非法、种子超 40 字。

### 3. 注入

```bash
python3 scripts/build_prompt.py <风格名>.style.json --subject "一只在窗台晒太阳的橘猫" --media image
```

输出顺序：`风格提示词种子 → 画面内容 → 风格约束（7 层，含配色占比与量化句）→ 必须保留 → 避免`。
`--compact` 只留种子 + 配色 + 量化 + 必须保留 + 避免（提示词长度受限的模型）；`--json` 额外给出
`negative`；`--media chart|ui` 自动跳过景深、bloom 等不适用字段。

GPT-image 系等叙事型模型：把结构化块改写成一个连贯段落（见 photo-portraits.md 第 4 节的骨架），
色值内联、负面压成一句。

### 4. 生成 —— 衔接生成技能

- 把 prompt 交给 glm-image / gpt-image-2 / agnes-image / oxwai-media 等生成技能，遵守它们各自的协议。
- **单人物图片走 oxwai-media 时**必须按其 cinematic-portrait 流程做七段式编译；style-dna 提供
  光线 / 色调 / 镜头 / 材质四段的内容，画幅以 DNA 的「画幅比例」为准。
- **不要把真人参考图作为图片输入传给生图模型** —— DNA 复刻靠文字锁风格，传图会把本人长相带进新图。
- 新角色的场景要服从 DNA 的极性：暗调参考图配暗场景，别让雪地/白棚把整张翻成高调。

### 5. 回检（交付前必做）

```bash
python3 scripts/compare.py --ref <参考图> out1.png out2.png        # 与参考图比
python3 scripts/compare.py --style <风格名>.style.json out.png      # 手边没有原图时
```

逐项给出 ✓ 锁定 / ~ 轻微漂移 / ✗ 明显漂移（画幅、极性、主色相、冷度、饱和度、暗部/亮部/有彩色占比、
色域覆盖率、外来色），并把漂移翻译成"改哪一层、提示词里写什么"。✗ 项改完 DNA → 重新注入 → 再生成；
~ 项按用途决定。不要凭肉眼说"像"。

## 三条铁律（取证时）
1. **剥离所有主体内容**：物体、人物、文字内容、标志本身都不写，只写"它们如何被呈现"。
2. **只保留具体且可量化的风格**：精确数值、材质名、明确位置；禁止"高级感 / 大气 / 好看 / 适中"。
3. **缺失即空值**：图里没有的维度填 `null`，切勿猜测。

## 文件
- `assets/forensic-prompt.txt` —— 取证提示词（可直接复制给任何多模态模型，也是自己填表的规范）
- `assets/examples/` —— `dark-gold-infographic`（设计图）、`cool-blue-soft-portrait`（照片，含取样数据）
- `references/field-guide.md` —— 逐字段判断标准、好/坏值对照、何时写 null、漂移修正
- `references/photo-portraits.md` —— 照片类专用：角色映射、量化目标、单段落模板、oxwai 衔接、实测漂移表
- `scripts/sample_colors.py` —— 像素取样（需要 Pillow）；`--into` 挂取样数据、`--crop` 局部取样
- `scripts/extract.py` —— 调用视觉模型 / 合并多份输出 + 稳定度报告（复用 glm-vision）
- `scripts/validate.py` —— 校验 schema 与铁律
- `scripts/build_prompt.py` —— 注入生成新提示词
- `scripts/compare.py` —— 成图回检 + 漂移诊断
