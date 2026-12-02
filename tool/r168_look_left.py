# -*- coding: utf-8 -*-
"""R168：在同一 wheat_c2 实例内向左分步转视角，寻找路肩围栏。

默认视角朝南，围栏在出生点前方左侧；只转鼠标、不前进、不切菜单。
"""
from __future__ import annotations

import time
from pathlib import Path

import r144_launch_capture as cap

REPORTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")


def main() -> int:
    """向左分两步转 400 个鼠标计数并抓图。"""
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
    for idx in (1, 2):
        cap.move_mouse(-200, 0)
        time.sleep(0.5)
        out = REPORTS / f"r168_wheat_c2_fence_lookL{idx}.png"
        size = cap.screenshot(hwnd, out)
        print(f"SAVED {out} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
