#!/usr/bin/env python3
"""style-dna 共享库：7 层 schema、JSON 提取、校验、颜色工具、提示词拼装。

被 scripts/ 下的 sample_colors / extract / validate / build_prompt 共用。
除 sample_colors 需要 Pillow 外，其余脚本只依赖标准库。
"""
from __future__ import annotations

import colorsys
import copy
import json
import re
from collections import Counter

# ---------------------------------------------------------------- schema

# 7 层 · 1 个文件。键的顺序就是输出、校验、拼装的顺序。
SCHEMA = {
    "整体": ("分类", "渲染技术", "运动或视角"),
    "色调栏": ("极性", "温度", "饱和度", "色相范围", "色值", "禁用色相"),
    "光照与大气": ("主光方向", "阴翳", "高光与bloom", "纹理与颗粒"),
    "构图与镜头": ("画幅比例", "布局语法", "视觉景别", "景深与焦点控制", "负空间比例"),
    "材质与几何": ("表面", "形状与边缘", "比例与尺度", "图标与线条风格", "图案"),
    "排版": ("主字体风格", "次级字体", "成对与比例", "文本处理"),
    "复现要点": ("必须保留", "避免", "风格提示词种子"),
}

# 取值受限的字段：字符串里应包含其中一项
ENUMS = {
    "分类": ("明信片", "3D", "矢量", "编辑", "界面", "混合"),
    "极性": ("明", "暗", "高对比", "低对比"),  # 明/暗 二选一 + 高/低对比 二选一
    "温度": ("冷", "中性", "暖"),
    "饱和度": ("静音", "平衡", "鲜艳"),
}
COLOR_ROLES = ("背景", "表面", "文字", "强调色")
MUST_KEEP_COUNT = 5        # "必须保留"恰好 5 条不可协商的特征
SEED_MAX_CHARS = 40        # 风格提示词种子 ≤ 40 字
ACCENT_MAX_PERCENT = 15    # 强调色只用于小面积焦点
NEUTRAL_MIN_PERCENT = 60   # 中性色（背景+表面）应占主导

# 多次运行合并时取"多数值"的字段；其余文本字段取最居中的一次运行
ENUM_PATHS = ("整体.分类", "色调栏.极性", "色调栏.温度", "色调栏.饱和度")
# 稳定度报告里按集合重合度比较的列表字段
LIST_PATHS = ("色调栏.禁用色相", "复现要点.必须保留", "复现要点.避免")

HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
PERCENT_RE = re.compile(r"^\s*(\d{1,3}(?:\.\d+)?)\s*%\s*$")

# 色相环分区（度），用于把"禁用色相"的名字映射到色相区间
HUE_BANDS = (
    ("红", 345, 15), ("橙", 15, 45), ("黄", 45, 70), ("绿", 70, 160),
    ("青", 160, 190), ("蓝", 190, 250), ("紫", 250, 290), ("粉", 290, 345),
)
HUE_ALIASES = {"red": "红", "orange": "橙", "yellow": "黄", "green": "绿",
               "cyan": "青", "blue": "蓝", "purple": "紫", "violet": "紫",
               "pink": "粉", "magenta": "粉"}
_HUE_KEYWORDS = [(name, name) for name, _, _ in HUE_BANDS] + list(HUE_ALIASES.items())


# ---------------------------------------------------------------- color

def hex_to_rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def rgb_to_hex(rgb):
    return "#%02X%02X%02X" % tuple(int(round(c)) for c in rgb)


def hex_to_hsv(value):
    r, g, b = (c / 255 for c in hex_to_rgb(value))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return h * 360, s, v


def luminance(value):
    r, g, b = hex_to_rgb(value)
    return 0.299 * r + 0.587 * g + 0.114 * b


def parse_percent(value):
    """"87.5%" -> 88（四舍五入到整数）；不是百分比则返回 None。"""
    m = PERCENT_RE.match(str(value)) if value is not None else None
    return int(round(float(m.group(1)))) if m else None


def hue_name(degrees):
    for name, lo, hi in HUE_BANDS:
        if lo <= hi:
            if lo <= degrees < hi:
                return name
        elif degrees >= lo or degrees < hi:
            return name
    return "红"


def is_neutral(value, s_min=0.25, v_min=0.2):
    _, s, v = hex_to_hsv(value)
    return s < s_min or v < v_min


def banned_hue_names(items):
    """把禁用色相列表（中英文皆可）映射到色环分区名。"""
    names = set()
    for item in items or []:
        text = str(item).lower()
        names.update(band for key, band in _HUE_KEYWORDS if key in text)
    return names


# ---------------------------------------------------------------- json

def _strip_json_comments(text):
    """去掉字符串之外的 // 行注释与 /* */ 块注释（模型爱在值后面加说明）。"""
    out, i, in_str, escaped = [], 0, False, False
    while i < len(text):
        ch = text[i]
        if in_str:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
            i += 1
        elif ch == '"':
            in_str = True
            out.append(ch)
            i += 1
        elif text.startswith("//", i):
            nl = text.find("\n", i)
            i = len(text) if nl < 0 else nl
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = len(text) if end < 0 else end + 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def extract_json_text(text):
    """从模型输出里取出第一个 JSON 对象。

    容忍 ```json 围栏、前后说明文字、// 注释、尾逗号、字符串内控制字符。
    解析失败抛 ValueError 并附片段。
    """
    body = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", body, re.S)
    if fence:
        body = fence.group(1).strip()
    start = body.find("{")
    if start < 0:
        raise ValueError("输出中没有找到 JSON 对象")
    # 先去注释再配对括号：注释里的引号或花括号会干扰配对
    cleaned = _strip_json_comments(body[start:])
    depth, in_str, escaped, end = 0, False, False, len(cleaned)
    for i in range(len(cleaned)):
        ch = cleaned[i]
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    candidate = cleaned[:end]
    for attempt in (candidate, re.sub(r",\s*([}\]])", r"\1", candidate)):
        for strict in (True, False):
            try:
                return json.loads(attempt, strict=strict)
            except json.JSONDecodeError:
                continue
    raise ValueError("JSON 解析失败，片段：\n" + candidate[:300])


NULL_STRINGS = {"null", "none", "n/a", "na", "-", "无", "（无）"}


def normalize_style(style):
    """把模型写成字符串的 "null" 变成真正的 null（否则注入时会把 null 当文字）。

    原地修改并返回同一个 dict；不做补键，缺失的键仍交给 validate_style 报错。
    """
    if not isinstance(style, dict):
        return style
    for block in style.values():
        if not isinstance(block, dict):
            continue
        for key, value in block.items():
            if isinstance(value, str) and value.strip().lower() in NULL_STRINGS:
                block[key] = None
    return style


def load_style(path):
    with open(path, encoding="utf-8") as f:
        style = extract_json_text(f.read())
    if not isinstance(style, dict):
        raise ValueError(f"{path}: 顶层不是 JSON 对象")
    return normalize_style(style)


def get_path(style, path):
    """按 "层.键" 取值，层缺失时返回 None。"""
    layer, key = path.split(".", 1)
    block = style.get(layer)
    return block.get(key) if isinstance(block, dict) else None


def leaf_items(style):
    """扁平化为 "层.键" -> 字符串，只含非空字符串字段。

    列表字段由 merge_runs 按集合重合度单独比较，色值数组按角色取均值。
    """
    out = {}
    for layer, keys in SCHEMA.items():
        block = style.get(layer)
        if not isinstance(block, dict):
            continue
        for key in keys:
            v = block.get(key)
            if isinstance(v, str) and v.strip():
                out[f"{layer}.{key}"] = v.strip()
    return out


# ---------------------------------------------------------------- validate

def validate_style(style):
    """按三条铁律 + 色彩规则校验，返回 (errors, warnings)。

    errors：结构不对，注入后行为不可预期，必须修。
    warnings：值可疑，由人对照参考图决定。
    """
    errors, warnings = [], []
    if not isinstance(style, dict):
        return ["顶层必须是单个 JSON 对象"], []
    for layer, keys in SCHEMA.items():
        block = style.get(layer)
        if block is None:
            errors.append(f"缺少整层「{layer}」—— 即使整层缺失也要写成全 null 的对象")
            continue
        if not isinstance(block, dict):
            errors.append(f"「{layer}」必须是对象，现在是 {type(block).__name__}")
            continue
        for unknown in sorted(set(block) - set(keys)):
            warnings.append(f"「{layer}.{unknown}」不在 schema 中，会被忽略")
        for key in keys:
            path = f"{layer}.{key}"
            if key not in block:
                errors.append(f"「{path}」缺失 —— 缺失即空值：显式写 null，切勿省略")
                continue
            value = block[key]
            if value is None:
                continue
            if key == "色值":
                _check_palette(value, path, errors, warnings)
            elif key in ("禁用色相", "必须保留", "避免"):
                if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
                    errors.append(f"「{path}」必须是字符串数组")
                elif not value:
                    warnings.append(f"「{path}」为空数组")
            elif key == "风格提示词种子":
                if not isinstance(value, str):
                    errors.append(f"「{path}」必须是字符串")
                elif not value.strip():
                    errors.append(f"「{path}」为空字符串；没有可写的就填 null")
                elif len(value.strip()) > SEED_MAX_CHARS:
                    warnings.append(
                        f"「{path}」{len(value.strip())} 字，超过 {SEED_MAX_CHARS} 字上限，建议压缩")
            elif not isinstance(value, str):
                errors.append(f"「{path}」必须是字符串或 null，现在是 {type(value).__name__}")
            else:
                _check_enum(key, value, path, warnings)
    must = get_path(style, "复现要点.必须保留")
    if isinstance(must, list) and len(must) != MUST_KEEP_COUNT:
        errors.append(f"「复现要点.必须保留」须恰好 {MUST_KEEP_COUNT} 条，现在是 {len(must)} 条")
    q = style.get("取样数据")
    if q is not None and not isinstance(q, dict):
        errors.append("「取样数据」必须是对象（由 sample_colors.py --into 写入）")
    _check_banned(style, warnings)
    return errors, warnings


def _check_enum(key, value, path, warnings):
    allowed = ENUMS.get(key)
    if not allowed:
        return
    if key == "极性":
        ok = (any(w in value for w in ("明", "暗"))
              and any(w in value for w in ("高对比", "低对比")))
        hint = '形如 "暗 | 高对比"'
    else:
        ok = any(opt in value for opt in allowed)
        hint = " / ".join(allowed)
    if not ok:
        warnings.append(f"「{path}」= “{value}” 不在可选值内（{hint}）")


def _check_palette(value, path, errors, warnings):
    if not isinstance(value, list):
        errors.append(f"「{path}」必须是数组：[{{\"角色\", \"色值\", \"占比\"}}, ...]")
        return
    total = accent = neutral = 0
    parsed_all = bool(value)
    for i, entry in enumerate(value, 1):
        label = f"「{path}」第 {i} 项"
        if not isinstance(entry, dict):
            errors.append(f"{label}必须是对象")
            continue
        role, hexv, pct = entry.get("角色"), entry.get("色值"), entry.get("占比")
        if role not in COLOR_ROLES:
            warnings.append(f"{label}角色 “{role}” 不在 {'/'.join(COLOR_ROLES)} 中")
        if not isinstance(hexv, str) or not HEX_RE.match(hexv):
            errors.append(f"{label}色值 “{hexv}” 不是 6 位十六进制（如 #1A1A1A）")
            continue
        p = parse_percent(pct)
        if p is None:
            parsed_all = False
            warnings.append(f"{label}占比 “{pct}” 应是百分比字符串（如 \"60%\"）")
        else:
            total += p
            if role == "强调色":
                accent += p
            if role in ("背景", "表面"):
                neutral += p
    if parsed_all and not 95 <= total <= 105:
        warnings.append(f"「{path}」占比之和 {total}%，应约为 100%")
    if accent > ACCENT_MAX_PERCENT:
        warnings.append(f"强调色合计 {accent}%，超过 {ACCENT_MAX_PERCENT}% —— 强调色只应用于小面积焦点")
    if parsed_all and neutral < NEUTRAL_MIN_PERCENT:
        warnings.append(
            f"中性色（背景+表面）合计 {neutral}%，未占主导（≥{NEUTRAL_MIN_PERCENT}%）；参考图本身如此可忽略")


def _check_banned(style, warnings):
    block = style.get("色调栏")
    if not isinstance(block, dict):
        return
    banned = banned_hue_names(block.get("禁用色相"))
    for entry in block.get("色值") or []:
        if not isinstance(entry, dict):
            continue
        hexv = entry.get("色值")
        if not (isinstance(hexv, str) and HEX_RE.match(hexv)) or is_neutral(hexv):
            continue
        name = hue_name(hex_to_hsv(hexv)[0])
        if name in banned:
            warnings.append(
                f"色值 {hexv}（{entry.get('角色')}）落在禁用色相「{name}」区间，禁用列表与色值需一致")


# ---------------------------------------------------------------- merge

def merge_runs(styles):
    """多次取证结果 -> 单个 style。

    枚举字段取多数值；色值按角色取 RGB 均值并归一到 100%；其余字段取"最居中"的
    一次运行（与各字段多数值吻合最多）。出现次数不足半数的角色视为漂移，丢弃。
    返回 (merged, report)，report[path] = (agree, n, majority_value, other_values)。
    """
    n = len(styles)
    leaves = [leaf_items(s) for s in styles]
    paths = list(dict.fromkeys(p for leaf in leaves for p in leaf))
    majority = {p: Counter(l[p] for l in leaves if p in l).most_common(1)[0][0]
                for p in paths}
    medoid = max(range(n), key=lambda i: sum(1 for p in paths if leaves[i].get(p) == majority[p]))
    merged = copy.deepcopy(styles[medoid])

    for p in ENUM_PATHS:
        if p in majority:
            layer, key = p.split(".", 1)
            if not isinstance(merged.get(layer), dict):
                merged[layer] = {}
            merged[layer][key] = majority[p]

    # 色值：同角色的项不直接平均（标题白和正文灰都是"文字"，平均会得到不存在的颜色），
    # 先把跨运行中颜色相近的项对齐成组；每组需 ≥ 半数运行支持，组内取 RGB 均值与占比均值。
    # 同一次运行里已有条目落到的组不再吸收该运行的第二个条目：作者有意分开列的近似色（卡片面 vs 描边）要保留。
    groups = []  # {"role", "sum": [R,G,B], "n", "pcts": [...], "runs": set()}
    for ri, s in enumerate(styles):
        block = s.get("色调栏")
        for e in (block.get("色值") if isinstance(block, dict) else None) or []:
            if not (isinstance(e, dict) and isinstance(e.get("色值"), str) and HEX_RE.match(e["色值"])):
                continue
            rgb, role = hex_to_rgb(e["色值"]), e.get("角色")
            cands = [(sum((a / g["n"] - b) ** 2 for a, b in zip(g["sum"], rgb)), g)
                     for g in groups if g["role"] == role and ri not in g["runs"]]
            dist, match = min(cands, key=lambda t: t[0]) if cands else (None, None)
            if match is not None and dist ** 0.5 < 60:
                match["sum"] = [a + b for a, b in zip(match["sum"], rgb)]
                match["n"] += 1
                match["pcts"].append(parse_percent(e.get("占比")))
                match["runs"].add(ri)
            else:
                groups.append({"role": role, "sum": list(rgb), "n": 1,
                               "pcts": [parse_percent(e.get("占比"))], "runs": {ri}})
    palette = []
    for g in groups:
        if len(g["runs"]) * 2 < n:
            continue
        pcts = [p for p in g["pcts"] if p is not None]
        palette.append({"角色": g["role"], "色值": rgb_to_hex([x / g["n"] for x in g["sum"]]),
                        "_pct": (sum(pcts) / len(pcts)) if pcts else 0.0})
    palette.sort(key=lambda e: -e["_pct"])
    total = sum(e["_pct"] for e in palette) or 100.0
    for e in palette:
        e["占比"] = f"{int(round(e['_pct'] * 100 / total))}%"
        del e["_pct"]
    if not isinstance(merged.get("色调栏"), dict):
        merged["色调栏"] = {}
    merged["色调栏"]["色值"] = palette

    report = {}
    for p in paths:
        vals = [l[p] for l in leaves if p in l]
        top = majority[p]
        report[p] = (sum(1 for v in vals if v == top), n, top,
                     sorted({v for v in vals if v != top}))
    # 列表字段逐字比较几乎必然不同，改看"各项是否在所有运行中都出现"
    for p in LIST_PATHS:
        sets = [s for s in (set(_str_list(get_path(st, p))) for st in styles) if s]
        if not sets:
            continue
        common, union = set.intersection(*sets), set.union(*sets)
        report[p] = (len(common), len(union), "、".join(sorted(common)) or "（无共有项）",
                     sorted(union - common))
    return merged, report


# ---------------------------------------------------------------- prompt

MEDIA_LABELS = {
    "image": "",
    "3d": "媒介：3D 渲染。",
    "chart": "媒介：信息图表 / 数据可视化。",
    "ui": "媒介：界面设计稿。",
    "video": "媒介：视频画面，运动特征按“运动或视角”执行。",
}
# 不同媒介下明显不适用的字段（值为 null 时本就跳过，这里处理"有值但不该套用"）
MEDIA_SKIP = {
    "chart": ("光照与大气.高光与bloom", "构图与镜头.视觉景别", "构图与镜头.景深与焦点控制"),
    "ui": ("光照与大气.高光与bloom", "构图与镜头.视觉景别", "构图与镜头.景深与焦点控制"),
}
_PROMPT_ROWS = (
    ("类型与渲染", ("整体.分类", "整体.渲染技术", "整体.运动或视角")),
    ("色调", ("色调栏.极性", "色调栏.温度", "色调栏.饱和度", "色调栏.色相范围")),
    ("配色", ()),
    ("光照", ("光照与大气.主光方向", "光照与大气.阴翳", "光照与大气.高光与bloom",
             "光照与大气.纹理与颗粒")),
    ("构图", ("构图与镜头.画幅比例", "构图与镜头.布局语法", "构图与镜头.视觉景别",
             "构图与镜头.景深与焦点控制", "构图与镜头.负空间比例")),
    ("材质与几何", ("材质与几何.表面", "材质与几何.形状与边缘", "材质与几何.比例与尺度",
                 "材质与几何.图标与线条风格", "材质与几何.图案")),
    ("排版", ("排版.主字体风格", "排版.次级字体", "排版.成对与比例", "排版.文本处理")),
)


def _txt(value):
    return value.strip() if isinstance(value, str) and value.strip() else None


def _str_list(value):
    return [v.strip() for v in (value or []) if isinstance(v, str) and v.strip()]


def quantified_line(style):
    """由「取样数据」生成量化约束句：亮部/暗部占比、饱和度、冷暖、有彩色占比。

    实测这些数字不写进提示词时，生图模型会系统性漂移（暗部 28%→59%、有彩色 34%→73%，
    皮肤被环境光染蓝）；写明后两张复刻图的饱和度回到 0.29/0.23（参考 0.23）。
    """
    stats = (style.get("取样数据") or {}).get("stats")
    if not isinstance(stats, dict):
        return None
    keys = ("dark_ratio", "light_ratio", "mean_saturation", "warm_bias_R_minus_B", "chromatic_ratio")
    if any(k not in stats for k in keys):
        return None
    warm = stats["warm_bias_R_minus_B"]
    temp = "偏冷" if warm < -8 else "偏暖" if warm > 8 else "中性"
    return (f"亮部约 {stats['light_ratio']:.0%}、暗部约 {stats['dark_ratio']:.0%}、"
            f"平均饱和度 S≈{stats['mean_saturation']:.2f}、整体{temp}（R−B {warm:+.0f}）、"
            f"有彩色像素约 {stats['chromatic_ratio']:.0%}")


def palette_line(style):
    entries = get_path(style, "色调栏.色值") or []
    return "、".join(f"{e.get('角色')} {e.get('色值')} {e.get('占比')}"
                    for e in entries if isinstance(e, dict))


def negative_prompt(style):
    """"避免" + 禁用色相，用 ；连接，供支持 negative prompt 的模型单独传入。"""
    items = _str_list(get_path(style, "复现要点.避免"))
    banned = _str_list(get_path(style, "色调栏.禁用色相"))
    if banned:
        items.append("色相：" + "、".join(banned))
    return "；".join(items)


def compose_prompt(style, subject, media="image", compact=False):
    """拼装顺序：种子 -> 画面内容 -> 风格约束（7 层）-> 必须保留 -> 避免。

    种子前置是方法本身的要求；主体紧随其后是因为生图模型对开头最敏感。
    null 字段一律跳过，避免把"无"当成要求喂给模型。
    """
    skip = MEDIA_SKIP.get(media, ())

    def g(path):
        return None if path in skip else get_path(style, path)

    parts = []
    label = MEDIA_LABELS.get(media, "")
    if label:
        parts.append(label)
    seed = _txt(get_path(style, "复现要点.风格提示词种子"))
    if seed:
        parts.append(seed + "。")
    parts.append(f"画面内容：{subject.strip().rstrip('。')}。")

    pal = palette_line(style)
    quant = quantified_line(style)
    if compact:
        if pal:
            parts.append("配色：" + pal + "。")
        if quant:
            parts.append("明暗量化：" + quant + "。")
    else:
        lines = []
        for name, paths in _PROMPT_ROWS:
            if name == "配色":
                vals = [f"按面积占比 {pal}"] if pal else []
                banned = _str_list(get_path(style, "色调栏.禁用色相"))
                if banned:
                    vals.append("禁用色相 " + "、".join(banned))
                if quant:
                    vals.append(quant)
            else:
                vals = []
                for p in paths:
                    v = _txt(g(p))
                    if v:
                        vals.append(f"色相范围 {v}" if p == "色调栏.色相范围" else v)
            if vals:
                lines.append(f"- {name}：" + "；".join(vals))
        if lines:
            parts.append("风格约束（逐条遵守）：\n" + "\n".join(lines))

    must = _str_list(get_path(style, "复现要点.必须保留"))
    if must:
        parts.append("必须保留：\n" + "\n".join(
            f"{i}. {m.rstrip('。')}" for i, m in enumerate(must, 1)))
    neg = negative_prompt(style)
    if neg:
        parts.append("避免：" + neg + "。")
    return "\n".join(parts)
