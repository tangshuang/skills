#!/usr/bin/env python3
"""把 style.json 注入新提示词：风格 DNA 锁定，只替换主体内容。

拼装顺序：风格提示词种子 -> 画面内容 -> 风格约束（7 层）-> 必须保留 -> 避免。
null 字段自动跳过，不把"无"当成要求喂给模型。

用法:
  python3 build_prompt.py style.json --subject "一只在窗台晒太阳的橘猫"
  python3 build_prompt.py style.json --subject "Q3 营收数据" --media chart
  python3 build_prompt.py style.json --subject "..." --compact        # 短提示词模型
  python3 build_prompt.py style.json --subject "..." --json           # 另带 negative
  python3 build_prompt.py style.json --seed-only                       # 只要 40 字种子
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stylelib import compose_prompt, get_path, load_style, negative_prompt  # noqa: E402

MEDIA = ("image", "3d", "chart", "ui", "video")


def main():
    p = argparse.ArgumentParser(description="由 style.json 生成新提示词（style-dna 第 3 步）")
    p.add_argument("style", help="style.json 路径")
    p.add_argument("--subject", help="新内容的主体描述（唯一允许变化的部分）")
    p.add_argument("--media", choices=MEDIA, default="image",
                   help="目标媒介（默认 image；chart/ui 会跳过景深、bloom 等不适用字段）")
    p.add_argument("--compact", action="store_true", help="只保留种子+配色+必须保留+避免")
    p.add_argument("--seed-only", action="store_true", help="只输出 40 字风格种子")
    p.add_argument("--json", action="store_true", help="输出 {prompt, negative} JSON")
    p.add_argument("-o", "--output", help="写入文件（默认打印到 stdout）")
    args = p.parse_args()

    try:
        style = load_style(args.style)
    except (OSError, ValueError) as e:
        sys.exit(str(e))

    if args.seed_only:
        text = get_path(style, "复现要点.风格提示词种子") or ""
        print(text)
        return
    if not args.subject:
        p.error("--subject 是必需的（除非用 --seed-only）")

    prompt = compose_prompt(style, args.subject, media=args.media, compact=args.compact)
    if args.json:
        prompt = json.dumps({"prompt": prompt, "negative": negative_prompt(style),
                             "media": args.media}, ensure_ascii=False, indent=2)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(prompt + "\n")
        print(f"saved: {args.output}")
    else:
        print(prompt)


if __name__ == "__main__":
    main()
