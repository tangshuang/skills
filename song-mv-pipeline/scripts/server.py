#!/usr/bin/env python3
"""对齐工具服务：静态文件（01-MV 根）+ 对齐数据持久化 API + 完整合成 API。

GET  /api/alignment          -> 读取 对齐工具/alignment_state.json（不存在则返回 {}）
POST /api/alignment          -> 原样写入该文件（校验 JSON 合法）
POST /api/assemble           -> 启动后台合成任务（assemble_final.py，按存档四点数据合成完整 MV）
GET  /api/assemble/status    -> 任务状态 {running, done, error, stage}
GET  /api/assemble/download  -> 下载合成结果（Content-Disposition 附件）
"""
import json
import subprocess
import sys
import threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent          # 01-MV 根（静态目录）
STATE = HERE / "alignment_state.json"
SCRIPT = HERE / "assemble_final.py"
FINAL = ROOT / "完整MV" / "对齐合成版.mp4"

JOB = {"running": False, "done": False, "error": None, "stage": "", "output": None}


def run_assemble():
    try:
        JOB.update(running=True, done=False, error=None, output=None, stage="启动合成脚本…")
        p = subprocess.Popen([sys.executable, str(SCRIPT)],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, cwd=str(ROOT))
        for line in p.stdout:
            line = line.strip()
            if line:
                JOB["stage"] = line[:160]
        code = p.wait()
        if code == 0 and FINAL.exists():
            JOB.update(running=False, done=True, stage="合成完成", output=str(FINAL))
        else:
            JOB.update(running=False, done=False, error=(JOB["stage"] or "合成失败"))
    except Exception as e:  # noqa: BLE001
        JOB.update(running=False, done=False, error=f"合成异常：{e}")


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")  # 全站禁缓存：页面/JS 永远取最新
        super().end_headers()

    def _send(self, code, body, ctype="application/json", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or []):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/alignment":
            self._send(200, STATE.read_bytes() if STATE.exists() else b"{}")
            return
        if path == "/api/versions":
            out = {}
            for f in ROOT.glob("MV 制作分段/*/*_量产*.mp4"):
                if "旧" in f.name:
                    continue
                out[f.name] = int(f.stat().st_mtime)
            self._send(200, json.dumps(out).encode())
            return
        if path == "/api/assemble/status":
            self._send(200, json.dumps(JOB).encode())
            return
        if path == "/api/assemble/download":
            out = JOB.get("output")
            if not (out and Path(out).exists()) and FINAL.exists():
                out = str(FINAL)  # 文件已在（如手动跑过脚本）也允许下载
            if not (out and Path(out).exists()):
                self._send(404, b'{"error":"no output"}')
                return
            name = f"{ROOT.name}_MV_{Path(out).name}"  # 从项目目录与输出文件名推导，不绑死具体歌曲
            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(Path(out).stat().st_size))
            self.send_header("Content-Disposition",
                             f"attachment; filename=\"aligned_mv.mp4\"; filename*=UTF-8''{quote(name)}")
            self.end_headers()
            with open(out, "rb") as f:
                while True:
                    chunk = f.read(1 << 20)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
            return
        # 旧名别名：被替换片段的旧 URL（无 r2 后缀）404 时，改发 r2 内容（兼容未刷新的旧页面）
        try:
            from urllib.parse import unquote
            rel = unquote(path).lstrip("/")
            fs_path = (ROOT / rel).resolve()
            if str(fs_path).startswith(str(ROOT)) and not fs_path.exists() and "_量产.mp4" in fs_path.name:
                alt = fs_path.with_name(fs_path.name.replace("_量产.mp4", "_量产r2.mp4"))
                if alt.exists():
                    self._send(200, alt.read_bytes(), "video/mp4")
                    return
        except Exception:
            pass
        super().do_GET()

    def do_POST(self):
        path = self.path.split("?")[0]
        if path == "/api/alignment":
            try:
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length)
                json.loads(body)  # 合法性校验，不通过则不落盘
            except Exception:
                self._send(400, b'{"error":"invalid json"}')
                return
            STATE.write_bytes(body)
            self._send(200, b'{"ok":true}')
            return
        if path == "/api/assemble":
            if JOB["running"]:
                self._send(200, json.dumps({"started": False, "running": True}).encode())
                return
            threading.Thread(target=run_assemble, daemon=True).start()
            self._send(200, json.dumps({"started": True, "running": True}).encode())
            return
        self._send(404, b'{"error":"not found"}')

    def log_message(self, fmt, *args):
        pass  # 静默，避免刷日志


if __name__ == "__main__":
    print(f"serving {ROOT} at http://127.0.0.1:8086  (state: {STATE})")
    ThreadingHTTPServer(("127.0.0.1", 8086), Handler).serve_forever()
