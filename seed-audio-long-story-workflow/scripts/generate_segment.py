#!/usr/bin/env python3
"""
seed-audio 单段音频生成脚本（脱离 Agent 环境后使用）。

通过火山引擎豆包语音 HTTP API 调用 seed-audio，使用环境变量
SEED_AUDIO_API_KEY 鉴权。支持三种模式：
  - T2A：纯文本描述生成
  - A2A：带参考音频生成（通过 @音频N 引用）
  - 图片参考：带参考图片生成

API 文档：https://docs.volcengine.com/docs/DoubaoVoice/audio-generation-http

环境变量：
  SEED_AUDIO_API_KEY    （必需）API Key，从火山引擎控制台获取
  SEED_AUDIO_BASE_URL   （可选）API 基础地址，默认
                         https://openspeech.bytedance.com

用法：
  # T2A 模式（纯文本描述）
  python3 generate_segment.py --prompt seg1.txt --output seg1.wav

  # A2A 模式（带参考音频，prompt 中用 @音频1 引用）
  python3 generate_segment.py --prompt seg1.txt --output seg1.wav \
      --audio-refs "https://example.com/voice1.wav"

  # 带音色 ID
  python3 generate_segment.py --prompt seg1.txt --output seg1.wav \
      --speaker "S_xxxxxxxx"

  # 带参考图片
  python3 generate_segment.py --prompt seg1.txt --output seg1.wav \
      --image-ref "https://example.com/scene.jpg"

  # 指定输出格式和采样率
  python3 generate_segment.py --prompt seg1.txt --output seg1.mp3 \
      --format mp3 --sample-rate 44100

注意：
  - 脚本仅依赖 Python 标准库（urllib），无需安装额外依赖。
  - 单次最长生成 120 秒音频，这就是分段生成的根本原因。
  - 参考音频最多 3 条，单条 <= 30 秒、<= 10MB。
  - 参考图片最多 1 张，<= 10MB，不能与参考音频混用。
"""

import argparse
import base64
import json
import os
import sys
import urllib.request
import urllib.error
import uuid


# ── 配置 ──────────────────────────────────────────────────────────

DEFAULT_BASE_URL = "https://openspeech.bytedance.com"
API_PATH = "/api/v3/tts/create"
MODEL = "seed-audio-1.0"
API_KEY_ENV = "SEED_AUDIO_API_KEY"
BASE_URL_ENV = "SEED_AUDIO_BASE_URL"


def get_api_key() -> str:
    key = os.environ.get(API_KEY_ENV, "").strip()
    if not key:
        sys.exit(
            f"错误：环境变量 {API_KEY_ENV} 未设置。\n"
            f"请先从火山引擎控制台获取 API Key，然后执行：\n"
            f"  export {API_KEY_ENV}=\"your-api-key\""
        )
    return key


def get_base_url() -> str:
    return os.environ.get(BASE_URL_ENV, DEFAULT_BASE_URL).rstrip("/")


# ── API 调用 ──────────────────────────────────────────────────────

def call_api(
    text_prompt: str,
    audio_refs: list[str] | None = None,
    speaker_id: str | None = None,
    image_ref: str | None = None,
    audio_format: str = "wav",
    sample_rate: int = 40000,
    speech_rate: int = 0,
) -> dict:
    """
    调用 seed-audio HTTP API，返回完整响应体。

    API 文档：https://docs.volcengine.com/docs/DoubaoVoice/audio-generation-http
    """
    base_url = get_base_url()
    api_key = get_api_key()

    url = f"{base_url}{API_PATH}"

    # 构建 references 数组
    references = []
    if speaker_id:
        references.append({"speaker": speaker_id})
    if audio_refs:
        for ref_url in audio_refs:
            references.append({"audio_url": ref_url})
    if image_ref:
        references.append({"image_url": image_ref})

    payload: dict = {
        "model": MODEL,
        "text_prompt": text_prompt,
        "audio_config": {
            "format": audio_format,
            "sample_rate": sample_rate,
            "speech_rate": speech_rate,
        },
    }
    if references:
        payload["references"] = references

    headers = {
        "Content-Type": "application/json",
        "X-Api-Key": api_key,
        "X-Api-Request-Id": str(uuid.uuid4()),
    }

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="replace")
        sys.exit(f"API 请求失败: HTTP {e.code}\n{error_body}")
    except urllib.error.URLError as e:
        sys.exit(f"网络错误: {e.reason}")

    # 检查业务错误码
    if body.get("code", 0) != 0:
        sys.exit(f"API 返回错误: code={body.get('code')}, message={body.get('message')}")

    return body


def save_audio(body: dict, output_path: str):
    """
    从 API 响应中保存音频文件。
    优先使用 url 下载，否则用 audio Base64 数据解码保存。
    """
    audio_url = body.get("url")
    audio_b64 = body.get("audio")

    if audio_url:
        print(f"从 URL 下载音频: {audio_url[:80]}...")
        urllib.request.urlretrieve(audio_url, output_path)
    elif audio_b64:
        print("从 Base64 数据保存音频...")
        audio_bytes = base64.b64decode(audio_b64)
        with open(output_path, "wb") as f:
            f.write(audio_bytes)
    else:
        sys.exit(f"响应中未找到音频数据，返回内容: {json.dumps(body, ensure_ascii=False)[:500]}")

    duration = body.get("duration", "?")
    print(f"保存完成: {output_path}（时长约 {duration} 秒）")


# ── 主流程 ──────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="seed-audio 单段音频生成（火山引擎 HTTP API）")
    parser.add_argument("--prompt", required=True, help="prompt 文本文件路径（UTF-8），最大 3000 字符")
    parser.add_argument("--output", required=True, help="输出音频文件路径（如 seg1.wav）")
    parser.add_argument("--audio-refs", nargs="*", default=None,
                        help="参考音频 URL 列表（A2A 模式，prompt 中用 @音频1/@音频2... 引用）")
    parser.add_argument("--speaker", default=None,
                        help="音色 ID（与 --audio-refs 互斥，二选一）")
    parser.add_argument("--image-ref", default=None,
                        help="参考图片 URL（不能与音频参考混用）")
    parser.add_argument("--format", default="wav", choices=["wav", "mp3", "pcm", "ogg_opus"],
                        help="输出音频格式（默认 wav）")
    parser.add_argument("--sample-rate", type=int, default=40000,
                        choices=[8000, 16000, 24000, 32000, 40000, 44100, 48000],
                        help="输出采样率（默认 40000）")
    parser.add_argument("--speech-rate", type=int, default=0,
                        help="语速调整 [-50, 100]，0 为默认（默认 0）")
    args = parser.parse_args()

    # 校验互斥参数
    if args.image_ref and (args.audio_refs or args.speaker):
        sys.exit("错误：--image-ref 不能与 --audio-refs 或 --speaker 同时使用")
    if args.speaker and args.audio_refs:
        sys.exit("错误：--speaker 与 --audio-refs 互斥，请二选一")

    # 读取 prompt 文件
    with open(args.prompt, "r", encoding="utf-8") as f:
        prompt = f.read().strip()

    if not prompt:
        sys.exit("错误：prompt 文件为空")
    if len(prompt) > 3000:
        sys.exit(f"错误：prompt 超过 3000 字符限制（当前 {len(prompt)} 字符），请拆分")

    # 判断模式
    if args.image_ref:
        mode = "图片参考"
    elif args.audio_refs:
        mode = "A2A（参考音频）"
    elif args.speaker:
        mode = "指定音色 ID"
    else:
        mode = "T2A（纯文本）"

    print(f"生成模式: {mode}")
    print(f"prompt 长度: {len(prompt)} 字符")
    print(f"输出格式: {args.format}, 采样率: {args.sample_rate}")
    if args.audio_refs:
        print(f"参考音频数: {len(args.audio_refs)}")

    # 调用 API
    body = call_api(
        text_prompt=prompt,
        audio_refs=args.audio_refs,
        speaker_id=args.speaker,
        image_ref=args.image_ref,
        audio_format=args.format,
        sample_rate=args.sample_rate,
        speech_rate=args.speech_rate,
    )

    # 保存音频
    save_audio(body, args.output)

    print(f"\n完成: {args.output}")


if __name__ == "__main__":
    main()
