# -*- coding: utf-8 -*-
"""R167：noclip 飞到围栏上空并俯视取证。

只用于确认围栏是否实际可见/被麦秆遮挡；不修改地图。
"""
from __future__ import annotations

import time
from pathlib import Path

import r144_launch_capture as cap

OUT_EAST = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r167_wheat_c2_fly_east.png")
OUT_DOWN = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r167_wheat_c2_fly_down.png")
KEYEVENTF_KEYUP = 0x0002


def press(vk: int, scan: int) -> None:
    """按下并抬起一个键。"""
    cap.user32.keybd_event(vk, scan, 0, 0)
    time.sleep(0.05)
    cap.user32.keybd_event(vk, scan, KEYEVENTF_KEYUP, 0)


def main() -> int:
    """切换 noclip，沿当前朝向前飞，再俯视抓图。"""
    hwnd = cap.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    cap.focus(hwnd)
    # Z 绑定 noclip；按一次并读取 console，确认是 ON。
    press(0x5A, 0x2C)
    time.sleep(0.8)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    last = text.rstrip().splitlines()[-1] if text.strip() else ""
    print("AFTER_Z", last)
    if "noclip ON" not in text[-200:]:
        press(0x5A, 0x2C)
        time.sleep(0.8)
        print("TOGGLE_AGAIN")

    cap.focus(hwnd)
    cap.user32.keybd_event(0x57, 0x11, 0, 0)  # W
    time.sleep(3.2)
    cap.user32.keybd_event(0x57, 0x11, KEYEVENTF_KEYUP, 0)
    time.sleep(0.8)
    cap.focus(hwnd)
    size = cap.screenshot(hwnd, OUT_EAST)
    print(f"SAVED {OUT_EAST} {size[0]}x{size[1]}")

    # 鼠标向下俯视，检查围栏与麦秆的遮挡关系。
    cap.move_mouse(0, 260)
    time.sleep(0.6)
    cap.focus(hwnd)
    size = cap.screenshot(hwnd, OUT_DOWN)
    print(f"SAVED {OUT_DOWN} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
