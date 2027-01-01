#!/usr/bin/env python3
"""成图回检：把生成结果与参考图（或 style.json 的取样数据）逐项对比，指出漂移与该修的那一层。

这是 style-dna 的闭环步骤：出图后先回检再交付，不要凭肉眼说"像"。
每项指标按容差判定：✓ 锁定 / ~ 轻微漂移（可接受）/ ✗ 明显漂移（要改）。
诊断把漂移翻译成"改 DNA 的哪一层、提示词里写什么"。

用法:
  python3 compare.py --ref ref.jpg out1.png [out2.png ...]   # 与参考图对比
  python3 compare.py --style s.json out.png                   # 没有原图时，与 style.json 的取样数据对比
  python3 compare.py --ref ref.jpg out.png --json             # 机器可读
"""
import argparse
import json
import os
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stylelib import hex_to_rgb, hue_name, hex_to_hsv, load_style  # noqa: E402

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    sys.exit("需要 Pillow：python3 -m pip install pillow")
from sample_colors import analyze, nearest_aspect  # noqa: E402

# 指标 -> (显示名, 单位, 锁定容差, 可接受容差)。容差为实测经验值。
METRICS = (
    ("warm_bias_R_minus_B", "冷度 R−B", "", 10, 20),
    ("mean_saturation", "饱和度 S", "", 0.05, 0.10),
    ("dark_ratio", "暗部占比", "%", 0.12, 0.25),
    ("light_ratio", "亮部占比", "%", 0.08, 0.15),
    ("chromatic_ratio", "有彩色占比", "%", 0.15, 0.30),
)
PALETTE_DIST = 60      # 曼哈顿色距，小于它算"落在参考色域内"（约等于欧氏 35）
FOREIGN_DIST = 70      # 欧氏色距，大于它且面积 ≥ 3% 算外来色
FOREIGN_MIN_PCT = 3.0


def dw(text):
    """显示宽度：全角/宽字符算 2。"""
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in str(text))


def pad(text, width):
    text = str(text)
    return text + " " * max(0, width - dw(text))


def fmt(value, unit):
    if unit == "%":
        return f"{value:.0%}"
    return f"{value:.1f}" if value < 0 else f"{value:.2f}"


def targets_from_image(path):
    r = analyze(path, 8, 28, 1024)
    return {"aspect": r["aspect"], "polarity": r["polarity"], "hue": r["dominant_chromatic_hue"],
            "stats": r["stats"], "colors": r["colors"]}


def targets_from_style(path):
    q = load_style(path).get("取样数据")
    if not q:
        sys.exit(f"{path} 没有「取样数据」—— 先跑 sample_colors.py <原图> --into {path}，或改用 --ref")
    return {"aspect": q.get("aspect"), "polarity": q.get("polarity"), "hue": q.get("dominant_chromatic_hue"),
            "stats": q.get("stats") or {}, "colors": q.get("colors") or []}


def palette_fidelity(ref_colors, out_path):
    """色域覆盖率（成图像素落在参考色域内的比例）与外来色（参考图里没有的大面积颜色）。"""
    ref_rgb = [hex_to_rgb(c["hex"]) for c in ref_colors if c.get("hex")]
    im = Image.open(out_path).convert("RGB")
    im.thumbnail((256, 256))
    data = im.tobytes()
    covered = 0
    n = len(data) // 3
    for i in range(0, len(data), 3):
        r, g, b = data[i], data[i + 1], data[i + 2]
        if min(abs(r - rr) + abs(g - gg) + abs(b - bb) for rr, gg, bb in ref_rgb) < PALETTE_DIST:
            covered += 1
    foreign = []
    for c in analyze(out_path, 8, 28, 1024)["colors"]:
        if c["pct"] < FOREIGN_MIN_PCT:
            continue
        rgb = hex_to_rgb(c["hex"])
        dmin = min((sum((a - b) ** 2 for a, b in zip(rgb, rr)) ** 0.5 for rr in ref_rgb), default=0)
        if dmin > FOREIGN_DIST:
            foreign.append((c["hex"], c["pct"], hue_name(hex_to_hsv(c["hex"])[0])))
    return covered / n if n else 0.0, foreign


def compare(target, out_path):
    r = analyze(out_path, 8, 28, 1024)
    s, t = r["stats"], target["stats"]
    rows = []  # (指标, 参考, 成图, 差值文本, 判定)
    bad = 0
    out_aspect = nearest_aspect(*r["size"])
    ok = out_aspect == target["aspect"]
    bad += not ok
    rows.append(("画幅比例", target["aspect"], out_aspect, "", "✓" if ok else "✗"))
    tp, op = target["polarity"], r["polarity"]
    t_bright, t_contrast = [x.strip() for x in tp.split("|")]
    o_bright, o_contrast = [x.strip() for x in op.split("|")]
    ok = t_bright == o_bright
    bad += not ok
    rows.append(("极性", tp, op, "", "✓" if ok else "✗"))
    if ok and t_contrast != o_contrast:
        rows[-1] = ("极性", tp, op, "", "~")
    ok = (target["hue"] or "") == (r["dominant_chromatic_hue"] or "")
    bad += not ok
    rows.append(("主色相", target["hue"] or "无", r["dominant_chromatic_hue"] or "无", "", "✓" if ok else "✗"))
    for key, label, unit, tol_ok, tol_warn in METRICS:
        if key not in s or key not in t:
            continue
        d = s[key] - t[key]
        ad = abs(d)
        mark = "✓" if ad <= tol_ok else "~" if ad <= tol_warn else "✗"
        bad += mark == "✗"
        if unit == "%":
            delta = f"{d:+.0%}"
        else:
            delta = f"{d:+.2f}"
        rows.append((label, fmt(t[key], unit), fmt(s[key], unit), delta, mark))
    if target["colors"]:
        cov, foreign = palette_fidelity(target["colors"], out_path)
        mark = "✓" if cov >= 0.70 else "~" if cov >= 0.50 else "✗"
        bad += mark == "✗"
        rows.append(("色域覆盖率", "—", f"{cov:.0%}", "", mark))
        for hx, pct, hue in foreign:
            rows.append(("外来色", "—", f"{hx} {pct:.0f}%（{hue}）", "", "✗"))
            bad += 1
    return r, rows, bad


def diagnose(target, r, rows):
    t, s = target["stats"], r["stats"]
    tips = []
    t_bright = target["polarity"].split("|")[0].strip()
    if t_bright != r["polarity"].split("|")[0].strip():
        tips.append("明暗反转：场景亮度与 DNA 相反 → 换一个与参考图明暗一致的场景"
                    "（暗调 DNA 选夜晚室内/暗房间，而不是雪地街道；明调 DNA 反之）")
    if "light_ratio" in s and s["light_ratio"] < t["light_ratio"] - 0.08:
        tips.append(f"缺亮部：主体不够亮 → 写明「主体是画面最明亮的部分，亮部约 {t['light_ratio']:.0%}」，"
                    "给主体一块冷白/纯白的面积（衣物、纸面）")
    if "light_ratio" in s and s["light_ratio"] > t["light_ratio"] + 0.08:
        tips.append("亮部过多：整体偏亮 → 压暗环境，减少白色面积")
    if "dark_ratio" in s and s["dark_ratio"] > t["dark_ratio"] + 0.12:
        tips.append(f"环境过暗 → 写明「暗部只占画面约 {t['dark_ratio']:.0%}」，提亮主体和中间调")
    if "dark_ratio" in s and s["dark_ratio"] < t["dark_ratio"] - 0.12:
        tips.append("环境过亮 → 换更暗的场景，或压暗背景")
    if "mean_saturation" in s and s["mean_saturation"] > t["mean_saturation"] + 0.05:
        tips.append(f"饱和度偏高 → 写明「平均饱和度 S≈{t['mean_saturation']:.2f}」，强调颜色含灰"
                    "（如「蓝灰是含灰的蓝而不是纯蓝」）")
    if "warm_bias_R_minus_B" in s and s["warm_bias_R_minus_B"] < t["warm_bias_R_minus_B"] - 10:
        tips.append("偏冷过度，皮肤多半被环境光染蓝 → 写明「肤色与唇色是画面唯一暖色，不被环境光染色」")
    if "warm_bias_R_minus_B" in s and s["warm_bias_R_minus_B"] > t["warm_bias_R_minus_B"] + 10:
        tips.append("偏暖 → 检查场景里是否混入暖黄光源（台灯、夕阳、木色家具）")
    if "chromatic_ratio" in s and s["chromatic_ratio"] > t["chromatic_ratio"] + 0.15:
        tips.append("环境色铺满全图 → 增加中性/冷白面积（衣物、墙面），让主色只落在环境上")
    if (target["hue"] or "") != (r["dominant_chromatic_hue"] or ""):
        tips.append(f"主色相变了（参考 {target['hue']}）→ 校对配色与禁用色相")
    for label, _, out, _, mark in rows:
        if label == "外来色":
            hx = out.split(" ")[0]
            hue = out.split("（")[-1].rstrip("）")
            if hue == (target["hue"] or ""):
                # 同一色相但更亮/更饱和：不是外来色，是主色被画"过"了
                tips.append(f"{out} 与主色相同色相但偏离参考色域 → 强调颜色含灰、降低饱和度，"
                            "不要把它加进禁用色相")
            else:
                tips.append(f"出现参考图没有的颜色 {out} → 把「{hue}」加入禁用色相，"
                            "并检查场景里是什么东西带进了它")
    return tips


def main():
    p = argparse.ArgumentParser(description="成图回检（style-dna 第 5 步）")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--ref", help="参考图路径")
    src.add_argument("--style", help="含「取样数据」的 style.json")
    p.add_argument("outputs", nargs="+", help="生成的图片，可多张")
    p.add_argument("--json", action="store_true", help="输出 JSON")
    args = p.parse_args()
    for f in ([args.ref] if args.ref else []) + args.outputs:
        if not os.path.isfile(f):
            sys.exit(f"图片不存在: {f}")
    target = targets_from_image(args.ref) if args.ref else targets_from_style(args.style)

    results, any_bad = [], 0
    for out in args.outputs:
        r, rows, bad = compare(target, out)
        any_bad += bad
        tips = diagnose(target, r, rows)
        results.append({"output": os.path.abspath(out), "rows": rows, "drift": bad, "tips": tips})
        if not args.json:
            print(f"回检：{os.path.basename(out)}")
            print(f"  {pad('指标', 12)}{pad('参考', 14)}{pad('成图', 20)}{'差值':>7}  判定")
            for label, t, o, d, mark in rows:
                print(f"  {pad(label, 12)}{pad(t, 14)}{pad(o, 20)}{d:>7}  {mark}")
            if tips:
                print("  诊断：")
                for tip in tips:
                    print(f"   · {tip}")
            else:
                print("  诊断：全部锁定，无需修改")
            print()
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print(f"结论：{len(args.outputs)} 张中 {sum(1 for x in results if x['drift'])} 张有明显漂移"
              + ("（✗ 项需按诊断修改后重新生成）" if any_bad else "，DNA 已锁定"))
    sys.exit(1 if any_bad else 0)


if __name__ == "__main__":
    main()
