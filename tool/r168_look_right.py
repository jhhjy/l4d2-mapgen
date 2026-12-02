# -*- coding: utf-8 -*-
"""R168：在同一 wheat_c2 实例内向右分步转视角，寻找路缘围栏。

出生点 6200,6200 朝南，围栏 6130,6120 位于西南方；
屏幕坐标上西南在右侧，因此先右转而不是左转。
"""
from __future__ import annotations

import time
from pathlib import Path

import r144_launch_capture as cap

REPORTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")


def main() -> int:
    """向右分两步转 400 个鼠标计数并抓图。"""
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
        cap.move_mouse(200, 0)
        time.sleep(0.5)
        out = REPORTS / f"r168_wheat_c2_fence_lookR{idx}.png"
        size = cap.screenshot(hwnd, out)
        print(f"SAVED {out} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
