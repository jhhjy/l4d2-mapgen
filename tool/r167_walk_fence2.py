# -*- coding: utf-8 -*-
"""R167：用正确的 W 虚拟键/扫描码沿土路前进，不触发 noclip 绑定。"""
from __future__ import annotations

import ctypes
import time
from ctypes import wintypes
from pathlib import Path

import r144_launch_capture as cap

OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r167_wheat_c2_fence_walk2.png")
KEYEVENTF_KEYUP = 0x0002
VK_W = 0x57
SCAN_W = 0x11


def key_w(down: bool) -> None:
    """按虚拟键 W 并带标准扫描码 0x11；避免被当成 noclip 绑定。"""
    flags = 0 if down else KEYEVENTF_KEYUP
    cap.user32.keybd_event(VK_W, SCAN_W, flags, 0)


def main() -> int:
    """先审计 console，再前进 3.2 秒抓图。"""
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

    cap.focus(hwnd)
    key_w(True)
    time.sleep(3.2)
    key_w(False)
    time.sleep(0.8)
    cap.focus(hwnd)
    size = cap.screenshot(hwnd, OUT)
    print(f"SAVED {OUT} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
