#!/usr/bin/env python3
"""对参考图运行取证提示词，产出 style.json（可多次运行求稳）。

两种输入：
  --image / --image-url    调用视觉模型（复用 glm-vision 技能的 analyze.py）
  --raw FILE [FILE ...]    直接使用已有的模型原始输出（任何来源），跳过 API

多次运行（--runs N 或多个 --raw）时会合并：枚举字段取多数值、色值按角色取均值、
其余字段取最居中的一次运行，并输出稳定度报告指出哪些字段在漂移。
每次运行的原始回答保存在 <输出名>.runN.txt 里备查。

用法:
  python3 extract.py --image ref.png -o style-dna/ref.style.json
  python3 extract.py --image ref.png --runs 3
  python3 extract.py --raw run1.txt run2.txt run3.txt -o style.json
"""
import argparse
import importlib.util
import json
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stylelib import (extract_json_text, merge_runs, normalize_style,  # noqa: E402
                      palette_line, validate_style)

PROMPT_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "assets", "forensic-prompt.txt")
GLM_VISION_DIRS = (
    os.path.expanduser("~/.agents/skills/glm-vision/scripts"),
    os.path.expanduser("~/.zcode/skills/glm-vision/scripts"),
    os.path.join(os.getcwd(), ".agents/skills/glm-vision/scripts"),
    os.path.join(os.getcwd(), ".zcode/skills/glm-vision/scripts"),
)


def read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def load_glm_vision():
    """按优先级查找 glm-vision 的 analyze.py 并以模块方式加载；找不到返回 None。"""
    for d in GLM_VISION_DIRS:
        path = os.path.join(d, "analyze.py")
        if os.path.isfile(path):
            spec = importlib.util.spec_from_file_location("glm_vision_analyze", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    return None


def build_prompt_text(args):
    """取证提示词 + 实测数据块（本地图片且装有 Pillow 时）。

    视觉模型对颜色的回答不可靠，实测色簇让它只能从真实取值里挑选。
    """
    prompt = read_text(args.prompt_file)
    if args.no_sample or not args.image:
        return prompt
    try:
        from sample_colors import measured_facts
        facts = measured_facts(args.image)
    except ImportError:
        sys.stderr.write("(未安装 Pillow，跳过实测数据注入)\n")
        return prompt
    return (prompt + "\n\n【实测数据】以下由像素取样得到，直接采用，不要自行估计颜色：\n"
            + facts + "\n")


def call_vision(mod, args):
    """调用一次视觉模型，返回回答文本。鉴权/编码/请求都复用 analyze.py。"""
    api_key = mod.resolve_api_key(args.api_key)
    image_ref = mod.load_image_as_data_url(args.image) if args.image else args.image_url
    ns = SimpleNamespace(prompt=build_prompt_text(args), model=args.model,
                         temperature=args.temperature, max_tokens=args.max_tokens)
    data = mod.request_completion(mod.build_payload(ns, image_ref), api_key)
    choice = (data.get("choices") or [{}])[0]
    if choice.get("finish_reason") == "length":
        sys.stderr.write(
            "⚠ 输出因 max_tokens 截断：用 --model glm-4.6v-flash 等上限更高的模型，"
            "或用 --max-tokens 调整\n")
    return mod.extract_text(data)


def print_stability(report, n):
    stable = [p for p, (a, total, _, _) in report.items() if a == total]
    drift = [p for p in report if p not in stable]
    print(f"稳定度报告（{n} 次运行）：{len(stable)}/{len(report)} 个字段完全一致")
    if not drift:
        return
    print("  漂移字段  agree/n  多数值  ≠ 其它值   （列表字段按 共有项/并集项 计）请对照原图裁定：")
    for p in drift:
        agree, total, top, others = report[p]
        others_s = " | ".join(o[:18] for o in others[:2])
        print(f"    {p:<22} {agree}/{total}  {top[:26]}" + (f"  ≠ {others_s}" if others_s else ""))


def main():
    p = argparse.ArgumentParser(description="参考图风格取证（style-dna 第 1 步，脚本路径）")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--image", help="本地参考图路径")
    src.add_argument("--image-url", help="参考图 URL")
    src.add_argument("--raw", nargs="+", help="已有的模型原始输出文件，可多个")
    p.add_argument("-o", "--output", help="输出路径（默认 style-dna/<图名>.style.json）")
    p.add_argument("--runs", type=int, default=1, help="调用视觉模型的次数（默认 1；求稳用 3）")
    p.add_argument("--model", default="glm-4v-flash", help="视觉模型（默认 glm-4v-flash）")
    p.add_argument("--temperature", type=float, default=0.3, help="取证用低温以减少漂移（默认 0.3）")
    p.add_argument("--max-tokens", type=int, default=None,
                   help="默认不传走模型默认；glm-4v-flash 上限 1024，7 层 JSON 可能不够，"
                        "此时换 --model glm-4.6v-flash")
    p.add_argument("--api-key", default=None, help="覆盖 $GLM_API_KEY")
    p.add_argument("--prompt-file", default=PROMPT_FILE, help="取证提示词文件")
    p.add_argument("--no-sample", action="store_true",
                   help="不把像素取样结果注入提示词（默认注入，以阻止模型编造颜色）")
    args = p.parse_args()

    if args.image and not os.path.isfile(args.image):
        sys.exit(f"图片不存在: {args.image}")
    if args.raw:
        stem = os.path.splitext(os.path.basename(args.raw[0]))[0].replace(".run1", "")
    else:
        stem = os.path.splitext(os.path.basename(args.image or "remote"))[0]
    output = args.output or os.path.join("style-dna", f"{stem}.style.json")
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)

    texts = []
    if args.raw:
        texts = [read_text(path) for path in args.raw]
    else:
        mod = load_glm_vision()
        if mod is None:
            sys.exit("找不到 glm-vision 技能的 analyze.py（已查找 ~/.agents/skills、~/.zcode/skills、"
                     "当前项目）。请安装 glm-vision，或改用 --raw 传入其它来源的模型原始输出。")
        for i in range(max(1, args.runs)):
            sys.stderr.write(f"→ 取证运行 {i + 1}/{args.runs} [model={args.model}]\n")
            text = call_vision(mod, args)
            raw_path = f"{os.path.splitext(output)[0]}.run{i + 1}.txt"
            with open(raw_path, "w", encoding="utf-8") as f:
                f.write(text)
            texts.append(text)

    styles = []
    for i, text in enumerate(texts, 1):
        try:
            styles.append(normalize_style(extract_json_text(text)))
        except ValueError as e:
            sys.stderr.write(f"第 {i} 份输出解析失败：{e}\n")
    if not styles:
        sys.exit("没有任何一份输出能解析为 JSON 对象。")

    if len(styles) == 1:
        result, report = styles[0], None
    else:
        result, report = merge_runs(styles)

    # 脚本路径能拿到原图，顺手挂上取样数据，后续注入与回检都不再需要原图
    if args.image and not args.no_sample:
        try:
            from sample_colors import analyze
            q = analyze(args.image, 8, 28, 1024)
            result["取样数据"] = {k: q[k] for k in ("aspect", "polarity", "temperature", "saturation",
                                                   "dominant_chromatic_hue", "stats", "colors")}
        except ImportError:
            pass

    errors, warnings = validate_style(result)
    with open(output, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"saved: {output}")
    print(f"配色: {palette_line(result) or '（空）'}")
    if report:
        print_stability(report, len(styles))
    for e in errors:
        print(f"  ✗ {e}")
    for w in warnings:
        print(f"  ! {w}")
    if not errors and not warnings:
        print("  校验通过，无警告")
    elif errors:
        print(f"  {len(errors)} 个错误必须修复后再注入：python3 validate.py \"{output}\"")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
