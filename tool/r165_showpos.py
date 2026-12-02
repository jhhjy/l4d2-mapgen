# -*- coding: utf-8 -*-
"""R165：向 island_c2 控制台粘贴 cl_showpos 1，关闭控制台后抓相机读数。"""
from __future__ import annotations

import ctypes
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
import r144_launch_capture as cap  # noqa: E402

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "reports" / "r165_island_c2_showpos.png"
user32 = ctypes.windll.user32
VK_CONTROL = 0x11
VK_V = 0x56
VK_RETURN = 0x0D
VK_OEM_3 = 0xC0


def key(vk: int, up: bool = False) -> None:
    """发送一次按键/抬键。"""
    user32.keybd_event(vk, 0, 2 if up else 0, 0)


def main() -> int:
    """注入 showpos 命令并抓图。"""
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    bad = cap.console_errors(text)
    print(f"CONSOLE_BYTES={cap.LOG.stat().st_size if cap.LOG.exists() else 0} BAD={bad}")
    if bad:
        return 2
    hwnd = cap.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 3
    cap.focus(hwnd)
    time.sleep(0.25)
    key(VK_OEM_3); time.sleep(0.05); key(VK_OEM_3, True)
    time.sleep(0.35)
    key(VK_CONTROL); key(VK_V); key(VK_V, True); key(VK_CONTROL, True)
    time.sleep(0.35)
    key(VK_RETURN); time.sleep(0.05); key(VK_RETURN, True)
    time.sleep(0.45)
    key(VK_OEM_3); time.sleep(0.05); key(VK_OEM_3, True)
    time.sleep(0.7)
    size = cap.screenshot(hwnd, OUT)
    print(f"SAVED {OUT} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
