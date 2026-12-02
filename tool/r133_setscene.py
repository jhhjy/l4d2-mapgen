# -*- coding: utf-8 -*-
"""R133：用控制台 setpos/setang 把玩家固定到出生点同一机位，便于前后对比。"""
import ctypes
import sys
import time
from ctypes import wintypes
from pathlib import Path

from r126_capture import find_window, focus, screenshot

user32 = ctypes.windll.user32
KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_KEYUP = 0x0002
VK_RETURN = 0x0D
VK_OEM_3 = 0xC0


def tap(vk: int, scan: int = 0) -> None:
    """按一次普通虚拟键。"""
    user32.keybd_event(vk, scan, 0, 0)
    time.sleep(0.03)
    user32.keybd_event(vk, scan, KEYEVENTF_KEYUP, 0)
    time.sleep(0.05)


def type_text(text: str) -> None:
    """用 Unicode 扫描码逐字符输入，兼容 Source 控制台。"""
    for ch in text:
        user32.keybd_event(0, ord(ch), KEYEVENTF_UNICODE, 0)
        time.sleep(0.01)
        user32.keybd_event(0, ord(ch), KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, 0)
        time.sleep(0.04)


def main() -> int:
    """打开控制台，设置统一坐标/角度，再截图。"""
    out = Path(sys.argv[1])
    x = float(sys.argv[2])
    y = float(sys.argv[3])
    z = float(sys.argv[4])
    yaw = float(sys.argv[5])
    hwnd = find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    focus(hwnd)
    time.sleep(0.3)
    tap(VK_OEM_3, 0x29)
    time.sleep(0.8)
    for cmd in (
        "sv_cheats 1",
        f"setpos {x:.2f} {y:.2f} {z:.2f}",
        f"setang 0 {yaw:.2f} 0",
    ):
        type_text(cmd)
        tap(VK_RETURN, 0x1C)
        time.sleep(0.5)
    tap(VK_OEM_3, 0x29)
    time.sleep(1.5)
    size = screenshot(hwnd, out)
    print(f"SAVED {out} {size[0]}x{size[1]} pos={x} {y} {z} yaw={yaw}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
