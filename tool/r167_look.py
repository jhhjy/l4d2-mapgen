# -*- coding: utf-8 -*-
"""R167：在同一 wheat_c2 实例内分步右转，校准到土路方向。"""
from __future__ import annotations

import ctypes
import time
from ctypes import wintypes
from pathlib import Path

import r144_launch_capture as cap

REPORTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
CENTER_STEPS = (0, 200, 400, 600)


def main() -> int:
    """从当前视角逐步右转并抓图，不前进。"""
    hwnd = cap.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    cap.focus(hwnd)
    rect = wintypes.RECT()
    cap.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    cap.user32.SetCursorPos((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
    cap.screenshot(hwnd, REPORTS / "r167_wheat_c2_look0.png")
    print("SAVED look0")
    for idx, step in enumerate(CENTER_STEPS[1:], start=1):
        # 每次只转 200 个鼠标计数，避免一次转过头。
        cap.move_mouse(200, 0)
        time.sleep(0.4)
        cap.screenshot(hwnd, REPORTS / f"r167_wheat_c2_look{idx}.png")
        print(f"SAVED look{idx} step={step}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
