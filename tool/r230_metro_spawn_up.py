# -*- coding: utf-8 -*-
"""R230 只读探针：进入 metro_c1 出生间，抬头确认上方是天空还是有实体天花。

沿用 R144 的窗口截图链路：只启动一个游戏实例，先读 console 无错误再键控，
不切菜单、不抓桌面。
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r144_launch_capture as rc  # noqa: E402  复用已验证的窗口与截图函数

GAME_DIR = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
EXE = GAME_DIR / "left4dead2.exe"
LOG = GAME_DIR / "left4dead2" / "console.log"
MAP = "metro_c1"
OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r230_metro_spawn_up_before.png")


def main() -> int:
    """启动、审计 console、抬头并抓出生间顶部。"""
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
    time.sleep(2.0)
    rc.focus(hwnd)
    if not rc.wait_map():
        print("MAP_LINE_WAIT_FAIL")
        return 3
    # 等贴图/光照稳定后再读 console，确认无错误才允许鼠标键控。
    time.sleep(18.0)
    text = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad = rc.console_errors(text)
    print(f"CONSOLE_BYTES={LOG.stat().st_size if LOG.exists() else 0} BAD={bad}")
    if bad:
        print("CONSOLE_ERROR_ABORT")
        return 4
    rc.focus(hwnd)
    rect = rc.wintypes.RECT()
    rc.user32.GetWindowRect(hwnd, rc.ctypes.byref(rect))
    rc.user32.SetCursorPos((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
    # 每次 -110 约 6 度；8 次约 50 度，拍出生间顶部。
    for _ in range(8):
        rc.move_mouse(0, -110)
    time.sleep(0.5)
    size = rc.screenshot(hwnd, OUT)
    print(f"SAVED {OUT} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
