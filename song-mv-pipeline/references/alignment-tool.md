# 对齐工具（手工对齐 + 合成触发）

三件套在本 skill 的 `scripts/` 目录：`server.py`、`index.html`、`assemble_final.py`。部署 = 整体拷贝到 `<MV项目>/对齐工具/`（`server.py` 以自身位置推导：`ROOT = 脚本目录的父目录` = MV 根）。

## 运行依赖

- `python3`（server / 合成脚本）
- `ffmpeg` + `ffprobe`（切片、合成、渐黑、字幕烧录）
- `opencv-python`（`cv2`）+ `numpy`（`assemble_final.py` 逐帧渲染；`pip3 install opencv-python numpy` 或 `uv pip install`）
- 浏览器（现代 Chrome/Safari 均可，页面用了 container query）

## 部署步骤

1. 拷贝三件套到 `<MV项目>/对齐工具/`。
2. 生成波形数据 `audio_peaks.json`（页面波形打底用，≈24 峰/秒；不生成则无波形显示但其余功能可用）：

```bash
cd <MV项目> && ffmpeg -i <歌名>.mp3 -ac 1 -ar 24000 -f f32le - 2>/dev/null | python3 -c "
import sys, struct, json
raw = sys.stdin.buffer.read()
n = len(raw) // 4
vals = struct.unpack('<%df' % n, raw[:n*4])
peaks = [round(max((abs(x) for x in vals[i:i+1000]), default=0), 4) for i in range(0, n, 1000)]
print(json.dumps({'peaks': peaks, 'duration': round(n / 24000, 3)}))
" > 对齐工具/audio_peaks.json
```

3. 按「改编点」一节改 `index.html`。

## 启动/停止

```bash
cd <MV项目> && nohup python3 对齐工具/server.py > /tmp/mv_align_server.log 2>&1 &
# 停止
lsof -ti :8086 | xargs kill
```
URL = `http://127.0.0.1:8086/对齐工具/index.html`。服务以 8086 端口为标识；lsof 验证。

## 数据模型（用户定义的四点模型，勿改动语义）

- **视频起始点 video_start**（歌曲时刻）/ **视频入点 clip_in**（素材内）/ **视频出点 clip_out**（素材内）/ **视频结束点 video_end = 起始点 + 时长**；`结束点 - 起始点 = 时长 = 出点 - 入点`。
- **拖拽语义**：拖左边缘 = 只改入点、右边缘钉死（起始点随入点联动，NLE trim）；拖右边缘 = 只改出点、左边缘不动；拖整块 = 起始点+结束点同移。
- **重叠层级规则**：块可自由重叠，**audio_start（起始点）最晚者覆盖**——预览 findActiveSegment 与 assemble_final 必须同规则。
- 空窗（无覆盖区间）→ 合成时自动回填（见 assembly-ffmpeg.md）。

## 工具功能清单（index.html 已实现）

- 波形打底（audio_peaks.json ≈24 峰值/秒）+ 全部片段块 + 字幕轨（SRT 固定歌曲时间）
- 拖拽/裁剪/帧级键盘微调（←/→ 整段、Q/A 入点、W/S 出点、Shift×10，1 帧=1/24s）
- 播放 = 原曲声底 + 预览自动换段连续重同步（>0.12s 漂移即校正）；播放头游标拖拽中隐藏、松手定位块首
- 选中态强化：辉光置顶、其余块压暗、全高引导线带精确时间标签、大裁剪手柄（命中区 9px）、拖拽跟手数值气泡
- 悬浮播放键（hover 显现）+ 缩放行中央播放键（无背景纯 icon），双键状态同步
- **存档持久化**：💾 保存对齐 / E 键 → `POST /api/alignment` 写 `对齐工具/alignment_state.json`；刷新自动 `GET` 载入；保存/载入失败均有右上角提示
- **素材版本化**：`/api/versions` 返回各 `_量产*.mp4` 的 mtime；ensureSrc 给 URL 加 `?v=mtime`；**15s 轮询自动感知**后端替换文件并强制刷新预览（无需刷新页面）
- **🎬 合成视频按钮**：自动先保存 → `POST /api/assemble` 后台合成 → 2s 轮询 status（按钮实时显示阶段）→ 完成自动弹下载

## 预滚段默认值

SEGMENTS 表中预滚段带 `preroll: <origin>` 字段；state 初始化自动算 `clip_in = nominal_start - preroll`、`clip_out = clip_in + 段长`——初始对齐即帧级正确，用户只需微调。

## 新增/替换片段文件时的三处同步

1. index.html SEGMENTS 表：`video` 路径（**用新文件名**，见 pitfalls §5）+ `video_dur`
2. 用户存档 alignment_state.json 对应条目（保留其余手工调整）
3. assemble_final.py 的素材解析（存档 `video` 字段优先 → glob `_量产*.mp4` 排除「旧」备份兜底）

## 服务生命周期（用户明确要求的纪律）

1. **完成初次合成后，主动提醒用户**：对齐不满意处可启动服务微调，微调完点「合成视频」重出。
2. 用户发起指令（启动服务/打开工具/微调）→ 用上面的命令启动，给 URL。
3. **微调结束或交付合成版后，主动提醒关闭服务**避免长期常驻占用内存；用户说停止立即 kill。重启服务不影响独立运行的合成进程（assemble_final 是独立 subprocess）。

## 改编点（换歌/换项目时）

index.html 需要改（文件头有注释清单）：`SONG_FILE`（原曲相对路径，播放声底用）、`SONG_DURATION`、SEGMENTS 表（id/name/nominal/preroll/video 路径/video_dur/type）、`fetch('../完整MV/完整MV.srt')` 字幕路径；并按上文命令重生成 `audio_peaks.json`。

server.py / assemble_final.py 无需改：server 端口/路径全按脚本位置推导，下载文件名按项目目录名生成；合成脚本自动探测 MV 根下唯一的音频文件作为原曲（多于一首会报错，保留一首即可）。

## 已修过的前端坑（改代码前必读）

- **未声明变量炸 init 链**：`audioPeaks` 没声明 → drawWaveform 抛 ReferenceError → init 中断 → 片段块不渲染/fitAll 不跑/监听丢失，呈现为"拖拽无作用"。JS 改完必须 `node --check` + 浏览器 console 零错验证。
- HTML 内相对路径必须 `../` 前缀（页面在 对齐工具/ 子目录）。
- selectSegment 每次 mousemove 重设 video.src → 重载闪烁（dataset.src 缓存判断）。
- 暂停函数要同时暂停音频源和 video 元素。
- 静态响应必须 `Cache-Control: no-store`（server.py end_headers 统一注入）——否则浏览器顽固缓存旧页面 JS，表现为"改了没效果/刷新也一样"。
- 旧文件名 URL 可能被浏览器缓存层顽固持有 → **替换内容必须换新文件名**（r2 后缀），服务端另配旧名 404 时回退发新文件的别名兜底（server.py do_GET）。
- drawtext 无字体回退：Menlo 渲染 CJK 出豆腐块，CJK 必须显式中文字体。
- drawbox 表达式变量是 `ih/iw`，不是 drawtext 的 `H`。
