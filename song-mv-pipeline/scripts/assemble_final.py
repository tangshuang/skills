#!/usr/bin/env python3
"""按 alignment_state.json（四点模型）合成完整 MV。

层级规则：同一歌曲时刻被多个片段覆盖时，video_start 最晚者胜（与对齐工具预览一致）。
输出：完整MV/对齐合成版.mp4（原曲铺底 + PingFang SC 字幕烧录）。
"""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
FPS = 24.0
STATE = HERE / "alignment_state.json"
OUT_DIR = BASE / "完整MV"
RAW = OUT_DIR / "_align_raw.mp4"
FINAL = OUT_DIR / "对齐合成版.mp4"


def stage(msg):
    print(f"STAGE {msg}", flush=True)


def fail(msg):
    print(f"ERROR {msg}", flush=True)
    sys.exit(1)


def ffmpeg(args, cwd=None):
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + args, check=True, cwd=cwd)


def main():
    if not STATE.exists():
        fail("尚无存档 alignment_state.json，请先在对齐工具中点「保存对齐」")
    # 原曲自动探测：MV 根下唯一音频文件（mp3 优先；多于一首则报错让用户清理）
    songs = sorted(p for ext in ("mp3", "m4a", "flac", "wav")
                   for p in BASE.glob(f"*.{ext}") if not p.name.startswith("."))
    if not songs:
        fail("MV 根目录下未找到原曲（mp3/m4a/flac/wav）")
    if len(songs) > 1:
        fail(f"MV 根目录下有多首候选原曲，请只保留一首：{[p.name for p in songs]}")
    song = songs[0]
    stage(f"原曲：{song.name}")
    d = json.loads(STATE.read_text())
    segs = [s for s in d["segments"] if s.get("clip_out", 0) - s.get("clip_in", 0) > 0.02]
    if not segs:
        fail("存档中没有有效片段")
    song_dur = float(d.get("song_duration", 199.992))
    total_frames = round(song_dur * FPS)
    total_sec = total_frames / FPS
    stage(f"读取存档：{len(segs)} 段有效，目标 {total_frames} 帧")

    segjson = json.loads((BASE / "MV 制作分段/segments.json").read_text())["segments"]
    unit = {s["id"]: s["unit_dir"] for s in segjson}

    # 每输出帧归属：video_start 最晚者覆盖（先画早的，后画晚的）
    owner = np.full(total_frames, -1, dtype=int)
    for s in sorted(segs, key=lambda x: x["video_start"]):
        a = max(0, round(s["video_start"] * FPS))
        b = min(total_frames, round((s["video_start"] + (s["clip_out"] - s["clip_in"])) * FPS))
        if b > a:
            owner[a:b] = segs.index(s)
    stage("重叠归属计算完成")

    # 探测画幅
    first = segs[0]
    vid0 = BASE / "MV 制作分段" / unit[first["id"]] / f"{first['id']}_量产.mp4"
    cap0 = cv2.VideoCapture(str(vid0))
    w = int(cap0.get(cv2.CAP_PROP_FRAME_WIDTH)) or 1366
    h = int(cap0.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 768
    cap0.release()

    vw = cv2.VideoWriter(str(RAW), cv2.VideoWriter_fourcc(*"avc1"), FPS, (w, h))
    caps = {}
    vid_paths = {}
    last_frames = {}
    written = 0
    DISSOLVE = 4  # 接缝叠化帧数（0.167s）

    # 逐帧渲染计划 plan[i] = (段序号, 源帧号)
    plan = [None] * total_frames
    for k, s in enumerate(segs):
        a = max(0, round(s["video_start"] * FPS))
        b = min(total_frames, round((s["video_start"] + (s["clip_out"] - s["clip_in"])) * FPS))
        base = round(s["clip_in"] * FPS)
        for i in range(a, b):
            plan[i] = (k, base + (i - a))

    # 黑屏空窗统一处理：用后一段开头帧向前回填（源内入点前帧，与正片源连续），
    # 不足则冻结后段首帧；尾部空窗冻结前段末帧
    fill_starts = set()
    i = 0
    while i < total_frames:
        if plan[i] is None:
            j = i
            while j < total_frames and plan[j] is None:
                j += 1
            if j < total_frames:
                k2, base = plan[j]
                for t in range(i, j):
                    idx = base - (j - t)
                    plan[t] = (k2, max(0, idx))
                fill_starts.add(i)
            elif i > 0:
                k1, last_idx = plan[i - 1]
                for t in range(i, total_frames):
                    plan[t] = (k1, last_idx)
                fill_starts.add(i)
            i = j
        else:
            i += 1

    # 分 run（连续同段）
    runs = []
    i = 0
    while i < total_frames:
        k = plan[i][0] if plan[i] else -1
        j = i
        while j < total_frames and ((plan[j] is None) == (k == -1) and (plan[j] is None or plan[j][0] == k)):
            j += 1
        runs.append((i, j, k))
        i = j

    # 接缝叠化表：相邻不同段接缝；回填段按其长度截叠化帧数，保证 alpha 收敛到 1
    dissolve_at = {}
    for (s1, e1, k1), (s2, e2, k2) in zip(runs, runs[1:]):
        if k1 != k2 and k1 >= 0 and k2 >= 0:
            D = min(DISSOLVE, e2 - s2) if s2 in fill_starts else DISSOLVE
            dissolve_at[s2] = (k1, D)
    stage(f"接缝叠化 {len(dissolve_at)} 处（≤{DISSOLVE} 帧）；黑屏空窗回填 {len(fill_starts)} 处")

    def open_cap(k):
        s = segs[k]
        if s["id"] not in vid_paths:
            cand = None
            if s.get("video"):
                cand = BASE / s["video"].lstrip("./")
            if not (cand and cand.exists()):
                g = [x for x in BASE.glob(f"MV 制作分段/*/{s['id']}_量产*.mp4") if "旧" not in x.name]
                cand = g[0] if g else (BASE / "MV 制作分段" / unit.get(s["id"], "") / f"{s['id']}_量产.mp4")
            vid_paths[s["id"]] = str(cand)
        if s["id"] not in caps:
            caps[s["id"]] = cv2.VideoCapture(vid_paths[s["id"]])
        return caps[s["id"]]

    for (rs, re_, k) in runs:
        if k < 0:
            black = np.zeros((h, w, 3), dtype=np.uint8)
            for _ in range(rs, re_):
                vw.write(black)
                written += 1
            continue
        s = segs[k]
        cap = open_cap(k)
        dis = dissolve_at.get(rs)
        prev_id = segs[dis[0]]["id"] if dis else None
        got = 0
        prev_frame = None
        cur_src = None
        for t in range(rs, re_):
            src_idx = plan[t][1]
            if cur_src is not None and src_idx == cur_src and s["id"] in last_frames:
                f = last_frames[s["id"]]            # 冻结重复帧：直接复用
            else:
                if cur_src is None or src_idx != cur_src + 1:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, src_idx)
                ok, f = cap.read()
                if not ok and s["id"] in last_frames:
                    f = last_frames[s["id"]]        # 源帧缺失 → 冻结该段最后已写帧
            cur_src = src_idx
            if dis and got < dis[1]:
                okp, fp = caps[prev_id].read()
                if okp:
                    prev_frame = fp
                elif prev_id in last_frames:
                    prev_frame = last_frames[prev_id]
                alpha = (got + 1) / dis[1]
                if prev_frame is not None:
                    f = cv2.addWeighted(prev_frame, 1.0 - alpha, f, alpha, 0.0)
            vw.write(f)
            written += 1
            got += 1
            last_frames[s["id"]] = f
        stage(f"写帧中 {re_}/{total_frames}")
    for c in caps.values():
        c.release()
    vw.release()
    stage(f"帧写入完成 {written}/{total_frames}")
    if written < total_frames * 0.95:
        fail(f"有效帧过少（{written}/{total_frames}），请检查存档")

    # PTS 修复
    fixed = OUT_DIR / "_align_fixed.mp4"
    ffmpeg(["-fflags", "+genpts", "-r", "24", "-i", str(RAW), "-r", "24", "-c:v", "copy", str(fixed)])
    stage("视频轨整理完成")

    # 原曲铺底
    song_m4a = OUT_DIR / "_align_song.m4a"
    ffmpeg(["-i", str(song), "-t", f"{total_sec:.6f}", "-vn", "-c:a", "aac", "-b:a", "192k", str(song_m4a)])
    stage("音频合成完成")

    # 混流（无字幕）
    no_sub = OUT_DIR / "_align_nosub.mp4"
    ffmpeg(["-i", str(fixed), "-i", str(song_m4a), "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "copy", "-shortest", str(no_sub)])
    stage("混流完成")

    # 字幕烧录 + 结尾渐黑（音频不变，黑场留给后期文字）
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                         "-show_entries", "stream=duration", "-of", "default=nw=1:nk=1", str(no_sub)],
                        capture_output=True, text=True)
    try:
        vdur = float(pr.stdout.strip())
    except ValueError:
        vdur = total_sec
    FADE_DUR, FADE_HOLD = 1.2, 1.8
    fade_st = max(0.0, vdur - FADE_HOLD - FADE_DUR)
    stage(f"结尾渐黑 {fade_st:.2f}s 起（{FADE_DUR}s 渐变，黑场 {FADE_HOLD}s 供后期文字）")
    ffmpeg(["-i", str(no_sub),
            "-vf", (f"fade=t=out:st={fade_st:.3f}:d={FADE_DUR},"
                    "subtitles=完整MV/完整MV.srt:force_style='FontName=PingFang SC,FontSize=15,"
                    "PrimaryColour=&H00FFFFFF,OutlineColour=&HC8000000,BackColour=&H80000000,"
                    "BorderStyle=1,Outline=1.3,Shadow=0.8,Bold=-1,MarginV=30'"),
            "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "copy",
            str(FINAL)], cwd=BASE)
    stage("字幕烧录完成")

    for t in (RAW, fixed, song_m4a, no_sub):
        Path(t).unlink(missing_ok=True)
    size_mb = FINAL.stat().st_size / 1e6
    stage(f"DONE 对齐合成版.mp4（{size_mb:.1f}MB）")


if __name__ == "__main__":
    main()
