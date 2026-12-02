# -*- coding: utf-8 -*-
"""R230：安装新 BSP 后进 metro_c1，先审计 console，再抬头拍吸顶灯。"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r144_launch_capture as rc  # noqa: E402

GAME_DIR = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
EXE = GAME_DIR / "left4dead2.exe"
LOG = GAME_DIR / "left4dead2" / "console.log"
MAP = "metro_c1"
OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r230_metro_spawn_lamp_after.png")


def main() -> int:
    """启动、等待载入、读 console、抬头抓图。"""
    if LOG.exists():
        LOG.unlink()
    if not rc.find_window():
        subprocess.Popen([
            str(EXE), "-novid", "-console", "-condebug", "-windowed", "-w", "1280", "-h", "720",
            "-nocef", "+map", MAP,
        ], cwd=str(GAME_DIR))
    hwnd = 0
    for _ in range(90):
        hwnd = rc.find_window()
        if hwnd:
            break
        time.sleep(0.6)
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    rc.focus(hwnd)
    # 固定等 45 秒，避开 Map 行写入时序差异；再读日志确认无错误。
    time.sleep(45.0)
    text = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad = rc.console_errors(text)
    print(f"CONSOLE_BYTES={LOG.stat().st_size if LOG.exists() else 0} MAP_LINE={'Map: '+MAP in text} BAD={bad}")
    if bad:
        print("CONSOLE_ERROR_ABORT")
        return 4
    rc.focus(hwnd)
    rect = rc.wintypes.RECT()
    rc.user32.GetWindowRect(hwnd, rc.ctypes.byref(rect))
    rc.user32.SetCursorPos((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
    for _ in range(13):
        rc.move_mouse(0, -110)
    time.sleep(0.8)
    size = rc.screenshot(hwnd, OUT)
    print(f"SAVED {OUT} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
