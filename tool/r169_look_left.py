# -*- coding: utf-8 -*-
"""R169：在同一 wheat_c3 实例内左转，拍摄道路左缘信箱。

先读 console 确认无错误；只移动鼠标，不输入控制台命令。
"""
from __future__ import annotations

import time
from pathlib import Path

import r144_launch_capture as cap

REPORTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")


def main() -> int:
    """左转两步并保存两张图。"""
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
    for idx in (1, 2):
        cap.move_mouse(-180, 0)
        time.sleep(0.5)
        out = REPORTS / f"r169_wheat_c3_mailbox_lookL{idx}.png"
        size = cap.screenshot(hwnd, out)
        print(f"SAVED {out} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
