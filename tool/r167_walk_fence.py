# -*- coding: utf-8 -*-
"""R167：沿 wheat_c2 土路前进约 420 单位，抓围栏视野。

键控前再次读 console，确认没有 STEAMAUTH / No Steam logon / 材质错误。
"""
from __future__ import annotations

import time
from pathlib import Path

import r144_launch_capture as cap

OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r167_wheat_c2_fence_walk.png")
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101


def key_w(down: bool) -> None:
    """PostMessage 键盘必须带扫描码；W=0x00570001。"""
    hwnd = cap.find_window()
    if down:
        cap.user32.PostMessageW(hwnd, WM_KEYDOWN, 0x57, 0x00570001)
    else:
        cap.user32.PostMessageW(hwnd, WM_KEYUP, 0x57, 0xC0570001)


def main() -> int:
    """先审计 console，再前进抓图。"""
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
