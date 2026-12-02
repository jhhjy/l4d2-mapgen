# -*- coding: utf-8 -*-
"""R169：在 island_c1 出生实例内抬头/转向，观察海滩与可用落点。

先读 console 确认无错误，再分步移动鼠标并抓图；不输入任何控制台命令。
"""
from __future__ import annotations

import time
from pathlib import Path

import r144_launch_capture as cap

REPORTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")


def main() -> int:
    """抬头两次、右转两次，保存四张观察图。"""
    hwnd = cap.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    bad = [p for p in ("STEAMAUTH", "No Steam logon", "Disconnect:", "Engine Error", "FATAL", "CModelLoader") if p in text]
    print(f"PRE_KEY_CONSOLE_BYTES={cap.LOG.stat().st_size if cap.LOG.exists() else 0} BAD={bad}")
    if bad:
        return 3
    cap.focus(hwnd)
    steps = [("up1", 0, -220), ("up2", 0, -220), ("right1", 220, 0), ("right2", 220, 0)]
    for name, dx, dy in steps:
        cap.move_mouse(dx, dy)
        time.sleep(0.6)
        out = REPORTS / f"r169_island_c1_look_{name}.png"
        size = cap.screenshot(hwnd, out)
        print(f"SAVED {out} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
