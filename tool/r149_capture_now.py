# -*- coding: utf-8 -*-
"""R149：已载入 wheat_c3 且默认视角下，只截游戏窗口。"""
from __future__ import annotations

from pathlib import Path

import r144_launch_capture as cap

OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r149_wheat_c3_tractor_final.png")


def main() -> int:
    """复核 console 后直接抓默认视角，不键控。"""
    hwnd = cap.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    bad = cap.console_errors(text)
    print(f"CONSOLE_BYTES={len(text.encode('utf-8'))} BAD={bad}")
    if "Map: wheat_c3" not in text or bad:
        print("CONSOLE_ERROR_ABORT")
        return 4
    cap.focus(hwnd)
    size = cap.screenshot(hwnd, OUT)
    print(f"SAVED {OUT} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
