# -*- coding: utf-8 -*-
"""R167：用正确的虚拟键/扫描码在已运行实例内移动。

用法：r167_move.py W|S|A|D 秒数 输出图
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import r144_launch_capture as cap

KEYS = {
    "W": (0x57, 0x11),
    "A": (0x41, 0x1E),
    "S": (0x53, 0x1F),
    "D": (0x44, 0x20),
}
KEYEVENTF_KEYUP = 0x0002


def main() -> int:
    """审计 console 后按指定键移动并抓图。"""
    key = sys.argv[1].upper() if len(sys.argv) > 1 else "W"
    seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(
        r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r167_wheat_c2_move.png"
    )
    hwnd = cap.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    bad = [p for p in ("STEAMAUTH", "No Steam logon", "Disconnect:", "Engine Error", "FATAL") if p in text]
    print(f"PRE_KEY_CONSOLE_BYTES={cap.LOG.stat().st_size if cap.LOG.exists() else 0} BAD={bad}")
    if bad:
        print("CONSOLE_ERROR_ABORT")
        return 3
    vk, scan = KEYS[key]
    cap.focus(hwnd)
    cap.user32.keybd_event(vk, scan, 0, 0)
    time.sleep(seconds)
    cap.user32.keybd_event(vk, scan, KEYEVENTF_KEYUP, 0)
    time.sleep(0.8)
    cap.focus(hwnd)
    size = cap.screenshot(hwnd, out)
    print(f"SAVED {out} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
