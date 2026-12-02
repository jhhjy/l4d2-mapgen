# -*- coding: utf-8 -*-
"""R168：在当前 wheat_c2 实例内微调 100 个鼠标计数，给围栏取完整构图。"""
from __future__ import annotations

import time
from pathlib import Path

import r144_launch_capture as cap

OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r168_wheat_c2_fence_final3.png")


def main() -> int:
    """左微调 100 计数并抓图。"""
    hwnd = cap.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    bad = [p for p in ("STEAMAUTH", "No Steam logon", "Disconnect:", "Engine Error", "FATAL") if p in text]
    print(f"PRE_KEY_CONSOLE_BYTES={cap.LOG.stat().st_size if cap.LOG.exists() else 0} BAD={bad}")
    if bad:
        return 3
    cap.focus(hwnd)
    cap.move_mouse(-50, 0)
    time.sleep(0.5)
    size = cap.screenshot(hwnd, OUT)
    print(f"SAVED {OUT} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


