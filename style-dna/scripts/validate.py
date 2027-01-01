#!/usr/bin/env python3
"""校验 style.json 是否符合 7 层 schema 与三条铁律。

错误（exit 1）必须修：键缺失、类型不对、"必须保留"不是 5 条、色值格式错。
警告（不影响 exit code）由人对照参考图决定：占比之和、强调色面积、
色值落入禁用色相、枚举值不在可选范围、种子超长。

用法:
  python3 validate.py style-dna/ref.style.json
  python3 validate.py style-dna/ref.style.json --quiet   # 只打印错误
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stylelib import load_style, validate_style  # noqa: E402


def main():
    p = argparse.ArgumentParser(description="校验 style.json（style-dna 第 2 步）")
    p.add_argument("style", help="style.json 路径")
    p.add_argument("--quiet", action="store_true", help="只打印错误")
    args = p.parse_args()
    try:
        style = load_style(args.style)
    except (OSError, ValueError) as e:
        sys.exit(str(e))
    errors, warnings = validate_style(style)
    for e in errors:
        print(f"✗ {e}")
    if not args.quiet:
        for w in warnings:
            print(f"! {w}")
    if errors:
        print(f"{len(errors)} 个错误，{len(warnings)} 个警告 —— 请修复后重新校验")
        sys.exit(1)
    print(f"通过：结构正确，{len(warnings)} 个警告")


if __name__ == "__main__":
    main()
