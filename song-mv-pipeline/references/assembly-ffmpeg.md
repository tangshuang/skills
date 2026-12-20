# 最终合成（assemble_final.py）与 ffmpeg 细节

`scripts/assemble_final.py` 部署到 `<MV项目>/对齐工具/` 后直接 `python3 assemble_final.py` 运行（也可由对齐工具「合成视频」按钮经 server 的 `/api/assemble` 触发，独立 subprocess，服务重启不影响它）。

## 合成流程（脚本内顺序）

1. **读存档** `alignment_state.json`（四点模型；无存档即报错提示先保存）。
2. **逐帧渲染计划** `plan[i] = (段序号, 源帧号)`：每段覆盖 `[video_start, video_start + (clip_out-clip_in))`，源帧号从 `clip_in*24` 起步进。
3. **黑屏空窗统一回填**：
   - 空窗（plan=None 区间）→ 用**后一段源视频入点之前的帧**向前回填（`idx = clip_in*FPS - (gap内距后段距离)`），与后段正片**源级连续**，接缝无痕；
   - 回填不足（入点=0 或空窗长于预滚）→ 冻结后段首帧；
   - **尾部空窗**（后面无段）→ 冻结前段末帧延伸。
4. **接缝叠化**：相邻不同段接缝，新段前 **4 帧（DISSOLVE）** 与前段尾交叉溶解（alpha 0.25→1.0 线性）。A 侧优先读源续帧（cap 停在上 run 末尾顺序读），源尽则**冻结 A 最后已写帧**。**B 段时间轴零偏移 → 口型安全**（6 帧会被观众察觉残留，4 帧定版）。回填段的叠化帧数按 run 长度截断保证 alpha 收敛到 1。
5. **写帧三态**：顺序（src_idx == cur+1 直接 read）/ 跳转（cap.set POS_FRAMES 后 read）/ 冻结复用（src_idx == cur 直接用 last_frames）。读失败 → 冻结该段最后已写帧（不跳帧）。
6. **genpts 整理**：`ffmpeg -fflags +genpts -r 24 -i raw -r 24 -c:v copy fixed`。
7. **原曲铺底**：`-i song -t total_sec -c:a aac`，混流 `-shortest`。
8. **字幕烧录 + 结尾渐黑**：先探测视频流实际时长 vdur，`fade=t=out:st=vdur-1.8-1.2:d=1.2` **先于** subtitles 滤镜（渐黑期间字幕保持可读），`-c:a copy` 音频不淡出。黑场 ~1.8s 留给后期文字。
9. 输出 `完整MV/对齐合成版.mp4`，中间产物清理。

## 已知特性（非 bug）

- cv2 VideoWriter 尾部丢 ~4 帧：视频流 199.83s vs 音频 199.96s，0.13s 差在渐黑尾部无观感。
- `-shortest` 会按音频长度截视频封装，尾部几帧被吃——同上无观感。
- 简单 HTTP 服务不支持 Range；Chrome 全量拉取视频可正常播放。

## 片尾致谢卡（drawtext/drawbox 模板）

在成片上追加：视频 `tpad=stop_mode=clone:stop_duration=10` 延长 + 音频 `apad=whole_dur=新时长`（结尾静音）。设 EB = 原视频流结束点（如 199.84）：

```
# L1 淡入上浮（PingFang SC）
drawtext=font='PingFang SC':fontsize=54:fontcolor=white@0.94:text='献给老程序员们':
  x='(w-text_w)/2':y='H*0.38-th/2-36*clip((t-EB-0.8)/1.2,0,1)':alpha='if(lt(t,EB+0.8),0,min((t-EB-0.8)/1.2,1))'
# 分割线从中心展开
drawbox=x='(iw-min((t-EB-2.4)/0.8,1)*560)/2':y='ih*0.38+56':w='min((t-EB-2.4)/0.8,1)*560':h=2:color=white@0.30:t=fill:enable='gte(t,EB+2.4)'
# L2 打字机：6 个前缀 drawtext 逐个 enable（同 x/y 叠栈，显示结果=最长已启用前缀）
drawtext=font='PingFang SC':fontsize=62:fontcolor=white@0.96:text='代码永不消逝'[:k]:x=503:y=412:enable='gte(t,EB+2.8+0.3*k)'
# 光标闪烁（Menlo 的 ▌ 方块；注意 CJK 别用 Menlo——drawtext 无字体回退，出豆腐块）
drawtext=font='Menlo':fontsize=62:fontcolor=white@0.9:text='▌':x=883:y=412:alpha='if(lt(t,EB+4.9),0,if(lt(mod(t-EB-4.9,1.2),0.6),1,0))'
```

要点：drawtext 表达式变量用 `H/W/th/tw`；drawbox 用 `ih/iw`（H 在 drawbox 未定义会报错）。filtergraph 内逗号用单引号包裹表达式保护。CJK 必须显式中文字体。

## 字幕烧录

```
ffmpeg -i no_sub.mp4 -vf "fade=...,subtitles=完整MV/完整MV.srt:force_style='FontName=PingFang SC,FontSize=15,PrimaryColour=&H00FFFFFF,OutlineColour=&HC8000000,BackColour=&H80000000,BorderStyle=1,Outline=1.3,Shadow=0.8,Bold=-1,MarginV=30'" -c:v libx264 -crf 18 -preset medium -c:a copy FINAL
```
- subtitles 路径按 **ffmpeg cwd** 解析：cwd=MV 根时写 `subtitles=完整MV/完整MV.srt`（裸文件名报 Unable to open）。
- SRT 时间轴固定于**歌曲时间**，与片段对齐无关——对齐调整后字幕不用重排。
- 想改字幕文本直接改 SRT 后重烧（如「叮嘱→叮咛」）。
