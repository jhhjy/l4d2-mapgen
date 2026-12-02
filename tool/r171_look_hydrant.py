# -*- coding: utf-8 -*-
"""R171：在已加载的 skyscraper_c1 内左右转头，定位消防栓实际屏幕方位。

键控前先读 console，确认无错误；只移动鼠标，不开枪、不移动角色。
"""
from __future__ import annotations

import time
from pathlib import Path

import r144_launch_capture as cap

REPORTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")


def main() -> int:
    """右转三步，再左转三步，逐一抓图。"""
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
    for label, dx in [("R1", 200), ("R2", 200), ("R3", 200),
                      ("L1", -200), ("L2", -200), ("L3", -200), ("L4", -200)]:
        cap.move_mouse(dx, 0)
        time.sleep(0.5)
        out = REPORTS / f"r171_skyscraper_c1_hydrant_{label}.png"
        size = cap.screenshot(hwnd, out)
        print(f"SAVED {out} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
