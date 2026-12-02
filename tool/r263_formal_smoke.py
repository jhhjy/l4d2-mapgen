# -*- coding: utf-8 -*-
"""R263：回退后的 maze_alone 正式基线单图 smoke。

只验证 R261 正式 BSP/NAV 在单实例 1280×720 下加载、无致命报错，
并抓一张出生点窗口截图；不按键、不改图、不启动第二实例。
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = "maze_alone"
CONSOLE = L4D / "console.log"
CFG = L4D / "cfg" / "r263_formal_smoke.cfg"
OUT_PNG = ROOT / "reports" / "r263_maze_alone_formal_smoke.png"
OUT_LOG = ROOT / "reports" / "r263_maze_alone_formal_smoke.log"
OUT = ROOT / "reports" / "r263_formal_smoke.json"
BAD = ("FATAL ERROR", "Engine Error", "Executable crashed", "Unable to load",
       "Failed to load", "not precached", "Map coordinate extents are too large",
       "missing stringtable dictionary")


def sha(p: Path) -> str:
    """返回大写 SHA256；不存在返回空串。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper() if p.exists() else ""


def find_window() -> int:
    """只找标题含 Left 4 Dead 2 的顶层窗口。"""
    u = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, _):
        title = ctypes.create_unicode_buffer(256)
        u.GetWindowTextW(h, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append(h)
        return True

    u.EnumWindows(cb, 0)
    return found[0] if found else 0


def focus(h: int) -> bool:
    """把游戏窗口切前台并核对句柄。"""
    u = ctypes.windll.user32
    u.ShowWindow(h, 9)
    u.BringWindowToTop(h)
    u.SetForegroundWindow(h)
    time.sleep(0.4)
    return u.GetForegroundWindow() == h


def main() -> int:
    """执行正式 smoke。"""
    proc = None
    try:
        out = subprocess.run(["tasklist"], capture_output=True, text=True,
                             encoding="utf-8", errors="ignore").stdout
        names = {line.split()[0].lower() for line in out.splitlines() if line.strip()}
        for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
            if n in names:
                raise RuntimeError(f"已有 {n} 在运行，拒绝启动第二实例")
        CFG.write_text("// R263 revert formal smoke\nr_drawviewmodel 0\ndirector_stop\n", encoding="utf-8")
        CONSOLE.unlink(missing_ok=True)
        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+exec", CFG.name, "+map", MAP, "coop",
        ], cwd=str(GAME))
        text = ""
        for _ in range(300):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if f"Map: {MAP}" in text:
                    break
        else:
            raise RuntimeError("正式图未载入")
        hwnd = 0
        for _ in range(60):
            hwnd = find_window()
            if hwnd:
                break
            time.sleep(0.3)
        if not hwnd:
            raise RuntimeError("没找到游戏窗口")
        focus(hwnd)
        time.sleep(8.0)
        sys.path.insert(0, str(ROOT / "tool"))
        import r144_launch_capture as cap
        size = cap.screenshot(hwnd, OUT_PNG)
        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        OUT_LOG.write_text(text, encoding="utf-8", errors="ignore")
        bad = [p for p in BAD if p in text]
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(2.0)
        CFG.unlink(missing_ok=True)
        res = {
            "round": "R263-formal-smoke",
            "map": MAP,
            "loaded": f"Map: {MAP}" in text,
            "bad": bad,
            "screenshot": str(OUT_PNG),
            "screenshot_size": list(size),
            "screenshot_bytes": OUT_PNG.stat().st_size if OUT_PNG.exists() else 0,
            "screenshot_sha256": sha(OUT_PNG),
            "formal_bsp_bytes": (L4D / "maps" / f"{MAP}.bsp").stat().st_size,
            "formal_bsp_sha256": sha(L4D / "maps" / f"{MAP}.bsp"),
            "formal_nav_bytes": (L4D / "maps" / f"{MAP}.nav").stat().st_size,
            "formal_nav_sha256": sha(L4D / "maps" / f"{MAP}.nav"),
            "temp_cleaned": not CFG.exists(),
        }
        OUT.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if not bad and res["loaded"] else 1
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
