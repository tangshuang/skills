#!/usr/bin/env python3
"""从参考图取样真实数值：主导色及占比、明暗/对比/冷暖/饱和度、宽高比。

为 style.json 的「色调栏」和「构图与镜头.画幅比例」提供精确数值，
避免凭感觉猜色值。需要 Pillow：python3 -m pip install pillow

取样策略：在 1024px 工作图上先细量化（64 色）保住小面积的颜色（标题白、
强调色金、细线条），再按色距归并近似色，所以不会被大面积的同色系占满名额。

用法:
  python3 sample_colors.py ref.jpg                 # 人读表格
  python3 sample_colors.py ref.jpg --json          # 机器可读
  python3 sample_colors.py ref.jpg --into s.json   # 把取样数据写进 style.json
  python3 sample_colors.py ref.jpg -k 10          列出更多色簇
  python3 sample_colors.py ref.jpg --merge-dist 12 # 面板只比底色浅一点时，细分背景/表面
  python3 sample_colors.py ref.jpg --crop 0.44,0.30,0.56,0.38   # 局部取样（唇色等小面积色）
  python3 sample_colors.py ref.jpg --size 2048    # 线条极细时提高工作尺寸
"""
import argparse
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stylelib import hex_to_hsv, hue_name, luminance, rgb_to_hex  # noqa: E402

try:
    from PIL import Image, ImageChops, ImageStat
except ImportError:  # pragma: no cover
    sys.exit("需要 Pillow：python3 -m pip install pillow")

ASPECTS = (("1:1", 1), ("4:5", 4 / 5), ("3:4", 3 / 4), ("2:3", 2 / 3), ("9:16", 9 / 16),
           ("16:9", 16 / 9), ("3:2", 3 / 2), ("4:3", 4 / 3), ("21:9", 21 / 9))
QUANT_COLORS = 64
CHROMA_S, CHROMA_V = 64, 51  # 有彩色像素阈值：S >= 0.25 且 V >= 0.2（0-255 刻度）


def nearest_aspect(width, height):
    ratio = width / height
    return min(ASPECTS, key=lambda a: abs(ratio - a[1]))[0]


def image_stats(im):
    """明暗/对比/冷暖/饱和度统计，全部走 PIL 的 C 实现，整图也不慢。"""
    n = im.size[0] * im.size[1]
    hist = im.convert("L").histogram()
    mean_lum = sum(i * h for i, h in enumerate(hist)) / n
    std = (sum(h * (i - mean_lum) ** 2 for i, h in enumerate(hist)) / n) ** 0.5
    r_mean, _, b_mean = ImageStat.Stat(im).mean
    hsv = im.convert("HSV")
    s_ch, v_ch = hsv.getchannel("S"), hsv.getchannel("V")
    sat = sum(i * h for i, h in enumerate(s_ch.histogram())) / n / 255
    mask = ImageChops.multiply(s_ch.point(lambda s: 255 if s >= CHROMA_S else 0),
                               v_ch.point(lambda v: 255 if v >= CHROMA_V else 0))
    chroma_n = mask.histogram()[255]
    cr, _, cb = ImageStat.Stat(Image.composite(im, Image.new("RGB", im.size), mask)).mean
    chroma_warm = (cr - cb) * n / chroma_n if chroma_n else 0.0
    return {
        "mean_luminance": round(mean_lum, 1),
        "luminance_std": round(std, 1),
        "dark_ratio": round(sum(hist[:64]) / n, 3),
        "light_ratio": round(sum(hist[193:]) / n, 3),
        "warm_bias_R_minus_B": round(r_mean - b_mean, 1),
        "mean_saturation": round(sat, 3),
        "chromatic_ratio": round(chroma_n / n, 3),
        "chromatic_warm_bias": round(chroma_warm, 1),
    }


def cluster_colors(work, merge_dist):
    """细量化后归并近似色，返回按面积降序的色簇 [{hex, pct}]。

    量化用快速八叉树而不是中位切分：中位切分按面积切盒子，2% 的强调色根本
    分不到盒子，会在这一步就消失；八叉树能保住少数派。
    """
    quant = work.quantize(colors=QUANT_COLORS, method=Image.Quantize.FASTOCTREE)
    pal = quant.getpalette()[:QUANT_COLORS * 3]
    counts = Counter(quant.tobytes())
    total = sum(counts.values())
    merged = []  # {"sum": [R,G,B] 颜色加权和, "n": 像素数}
    for idx, cnt in counts.most_common():
        rgb = pal[idx * 3: idx * 3 + 3]
        for m in merged:
            mean = [s / m["n"] for s in m["sum"]]
            if sum((a - b) ** 2 for a, b in zip(mean, rgb)) ** 0.5 < merge_dist:
                m["sum"] = [s + c * cnt for s, c in zip(m["sum"], rgb)]
                m["n"] += cnt
                break
        else:
            merged.append({"sum": [c * cnt for c in rgb], "n": cnt})
    clusters = [{"hex": rgb_to_hex([s / m["n"] for s in m["sum"]]),
                 "pct": round(100 * m["n"] / total, 2)} for m in merged]
    return merge_chromatic_families(clusters)


def merge_chromatic_families(clusters, big_pct=5.0, min_family_pct=0.3):
    """小面积的同色相碎片（抗锯齿产生的各种深浅）合成一个色族。

    代表色取最鲜艳的成员而不是面积均值 —— 均值会把亮金和暗金算成脏棕色。
    面积 ≥ big_pct 的大色簇保持独立，避免把大面积有彩色图的明暗结构压扁。
    """
    out, families = [], {}
    for c in clusters:
        h, s, v = hex_to_hsv(c["hex"])
        if c["pct"] < big_pct and s >= 0.25 and v >= 0.2:
            families.setdefault(hue_name(h), []).append((s * v, c))
        else:
            out.append(c)
    for members in families.values():
        total = sum(c["pct"] for _, c in members)
        if total >= min_family_pct:
            out.append({"hex": max(members, key=lambda m: m[0])[1]["hex"], "pct": round(total, 2)})
        else:
            out.extend(c for _, c in members)
    out.sort(key=lambda c: -c["pct"])
    return out


def guess_roles(clusters):
    """按面积与亮度/饱和度猜角色，只是建议，由看图的人确认。

    背景 = 面积最大；表面 = 面积 ≥5% 且亮度接近背景；文字 = 与背景亮度差最大的
    小面积色；强调色 = 最饱和的小面积色。
    """
    roles = ["-"] * len(clusters)
    if not clusters:
        return roles
    roles[0] = "背景"
    bg = luminance(clusters[0]["hex"])
    for i, c in enumerate(clusters[1:], 1):
        if c["pct"] >= 5 and abs(luminance(c["hex"]) - bg) < 30:
            roles[i] = "表面"
    small = [i for i in range(1, len(clusters)) if clusters[i]["pct"] <= 20]
    rest = [i for i in small if roles[i] == "-"]
    # 先挑强调色（最饱和的小面积色），否则亮金会被当成"最亮的文字"
    accent_cands = [i for i in rest if clusters[i]["pct"] <= 15]
    if accent_cands:
        accent = max(accent_cands, key=lambda i: hex_to_hsv(clusters[i]["hex"])[1])
        if hex_to_hsv(clusters[accent]["hex"])[1] >= 0.35:
            roles[accent] = "强调色"
    rest = [i for i in rest if roles[i] == "-"]
    if rest:
        text = (max if bg < 128 else min)(rest, key=lambda i: luminance(clusters[i]["hex"]))
        if abs(luminance(clusters[text]["hex"]) - bg) > 60:
            roles[text] = "文字"
    return roles


def analyze(path, k, merge_dist, size, crop=None):
    im = Image.open(path).convert("RGB")
    full_w, full_h = im.size
    if crop:  # 只取样局部：唇色、小面积强调物在整图里会被淹没
        l, t, r, b = crop
        im = im.crop((int(l * full_w), int(t * full_h), int(r * full_w), int(b * full_h)))
    width, height = im.size
    work = im.copy()
    work.thumbnail((size, size))
    stats = image_stats(work)

    all_clusters = cluster_colors(work, merge_dist)
    clusters = all_clusters[:k]
    for c, role in zip(clusters, guess_roles(clusters)):
        h, s, _ = hex_to_hsv(c["hex"])
        c["角色建议"] = role
        c["亮度"] = round(luminance(c["hex"]))
        c["饱和度"] = round(s, 2)
        c["色相"] = hue_name(h)

    # 阈值是经验值，输出的是"建议"，最终由看图的人确认。
    # 对比度看"背景 vs 最显眼前景色"的亮度差，而不是全局标准差：
    # 暗底白字的设计图暗部占绝对多数，全局标准差会偏低，但肉眼是高对比。
    # 用完整色簇列表算，不受 -k 截断影响（否则小 k 会把亮部截掉、误判成低对比）。
    bg_lum = luminance(all_clusters[0]["hex"]) if all_clusters else 0
    prominent = [c for c in all_clusters if c["pct"] >= 1]
    gap = max((abs(luminance(c["hex"]) - bg_lum) for c in prominent), default=0)
    chromatic = ([c for c in clusters if c["饱和度"] >= 0.35]
                 or [c for c in clusters if c["饱和度"] >= 0.25])  # 低饱和图退一级阈值
    dominant_hue = max(chromatic, key=lambda c: c["pct"])["色相"] if chromatic else None
    stats["background_luminance"] = round(bg_lum)
    stats["foreground_gap"] = round(gap)
    return {
        "image": os.path.abspath(path),
        "size": [width, height],
        "aspect": nearest_aspect(width, height),
        "polarity": f"{'暗' if bg_lum < 128 else '明'} | {'高对比' if gap >= 110 else '低对比'}",
        "temperature": ("暖" if stats["warm_bias_R_minus_B"] > 8 else
                        "冷" if stats["warm_bias_R_minus_B"] < -8 else "中性"),
        "saturation": ("鲜艳" if stats["mean_saturation"] > 0.45 else
                       "静音" if stats["mean_saturation"] < 0.2 else "平衡"),
        "dominant_chromatic_hue": dominant_hue,
        "stats": stats,
        "colors": clusters,
    }


def measured_facts(path):
    """生成注入取证提示词的实测数据块。

    弱视觉模型会套用刻板配色而不是真的取样（实测 glm-4v-flash 把琥珀金海报说成
    蓝青配色），把像素级事实喂给它，让它只能从真实色簇里挑选。
    """
    coarse = analyze(path, 8, 28, 1024)
    fine = analyze(path, 6, 10, 1024)
    fmt = lambda cs: "；".join(
        f"{c['hex']} {c['pct']:.0f}%" + (f"（建议{c['角色建议']}）" if c["角色建议"] != "-" else "")
        for c in cs)
    return "\n".join([
        f"- 画幅比例 {coarse['aspect']}",
        f"- 极性 {coarse['polarity']}；温度 {coarse['temperature']}；饱和度 {coarse['saturation']}；"
        f"有彩色像素 {coarse['stats']['chromatic_ratio']:.1%}，"
        f"主色相 {coarse['dominant_chromatic_hue'] or '无'}",
        f"- 色簇：{fmt(coarse['colors'])}",
        f"- 细分色簇（可区分页面底色与面板色）：{fmt(fine['colors'])}",
        '  "色值"只能从上述色簇中挑选并归并到 背景/表面/文字/强调色，占比之和为 100%；'
        '"禁用色相"不得包含实测主色相。',
    ])


def print_human(r):
    w, h = r["size"]
    s = r["stats"]
    print(f"图片: {r['image']}  {w}x{h}  ({r['aspect']})")
    print(f"极性建议: {r['polarity']}   (背景亮度 {s['background_luminance']}, "
          f"前景最大亮度差 {s['foreground_gap']}, 暗部 {s['dark_ratio']:.0%}, 亮部 {s['light_ratio']:.0%})")
    print(f"温度建议: {r['temperature']} (整体 R−B {s['warm_bias_R_minus_B']:+}, "
          f"有彩色内 R−B {s['chromatic_warm_bias']:+})   "
          f"饱和度建议: {r['saturation']} (平均 S {s['mean_saturation']})")
    print(f"有彩色像素 {s['chromatic_ratio']:.1%}，主色相: {r['dominant_chromatic_hue'] or '无'}")
    print("色簇（角色仅为建议，请对照图片确认）:")
    for c in r["colors"]:
        print(f"  {c['角色建议']:<4} {c['hex']}  {c['pct']:>5}%   亮度 {c['亮度']:>3}  "
              f"饱和 {c['饱和度']:.2f}  色相 {c['色相']}")
    print("按 背景/表面/文字/强调色 归并后写入「色值」，总和应约为 100%。")


def main():
    p = argparse.ArgumentParser(description="参考图色彩与明暗取样（style-dna 第 1 步辅助）")
    p.add_argument("image", help="参考图路径")
    p.add_argument("-k", type=int, default=8, help="列出的色簇数量（默认 8）")
    p.add_argument("--merge-dist", type=float, default=28,
                   help="归并色距 0-441（默认 28；面板只比底色浅一点时调到 10-15）")
    p.add_argument("--size", type=int, default=1024, help="工作图长边像素（默认 1024）")
    p.add_argument("--crop", help="只取样局部：左,上,右,下 为 0-1 比例，如 0.44,0.30,0.56,0.38")
    p.add_argument("--json", action="store_true", help="输出 JSON")
    p.add_argument("--into", metavar="STYLE_JSON",
                   help="把取样结果作为「取样数据」写入 style.json（注入时自动生成量化约束句，回检时作为目标值）")
    args = p.parse_args()
    if not os.path.isfile(args.image):
        sys.exit(f"图片不存在: {args.image}")
    if args.into and args.crop:
        sys.exit("--into 只用于整图取样（局部数据不能代表整张图），请去掉 --crop")
    crop = None
    if args.crop:
        try:
            crop = tuple(float(x) for x in args.crop.split(","))
            assert len(crop) == 4 and all(0 <= x <= 1 for x in crop) and crop[0] < crop[2] and crop[1] < crop[3]
        except (ValueError, AssertionError):
            sys.exit("--crop 格式应为 左,上,右,下 四个 0-1 之间的数")
    result = analyze(args.image, max(2, min(args.k, 32)),
                     max(1.0, min(args.merge_dist, 441.0)), max(64, min(args.size, 4096)), crop)
    if args.into:
        attach_stats(result, args.into)
        print_human(result)
        return
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_human(result)


def attach_stats(result, style_path):
    """把整图取样结果挂到 style.json 的「取样数据」键下（文件需已存在且可解析）。"""
    from stylelib import load_style
    style = load_style(style_path)
    style["取样数据"] = {k: result[k] for k in
                       ("aspect", "polarity", "temperature", "saturation",
                        "dominant_chromatic_hue", "stats", "colors")}
    with open(style_path, "w", encoding="utf-8") as f:
        json.dump(style, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"取样数据已写入 {style_path}")


if __name__ == "__main__":
    main()
