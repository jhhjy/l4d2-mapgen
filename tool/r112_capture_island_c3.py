# -*- coding: utf-8 -*-
"""R112：island_c3 同实例抬头场景截图。

约束：
1. 只抓 Left 4 Dead 2 的 D3D 窗口，不抓桌面；
2. 1280×720 单窗口，不切菜单；
3. 只移动鼠标抬头，不按键盘；
4. 先由外部脚本确认 console 无异常后才运行本脚本。
"""
from __future__ import annotations

import ctypes
import sys
import time
from ctypes import wintypes
from pathlib import Path

from PIL import Image

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
MOUSEEVENTF_MOVE = 0x0001


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


def find_window() -> int:
    return user32.FindWindowW(None, "Left 4 Dead 2 - Direct3D 9")


def focus(hwnd: int) -> bool:
    """把游戏窗口切到前台；不操作其他窗口内容。"""
    fg = user32.GetForegroundWindow()
    if fg != hwnd:
        target_thread = user32.GetWindowThreadProcessId(hwnd, None)
        fg_thread = user32.GetWindowThreadProcessId(fg, None)
        attached = False
        if target_thread and fg_thread and target_thread != fg_thread:
            attached = bool(user32.AttachThreadInput(fg_thread, target_thread, True))
        user32.ShowWindow(hwnd, 9)
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        time.sleep(0.35)
        if attached:
            user32.AttachThreadInput(fg_thread, target_thread, False)
    return user32.GetForegroundWindow() == hwnd


def screenshot(hwnd: int, out: Path) -> tuple[int, int]:
    """PrintWindow 只读游戏窗口像素。"""
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    w, h = rect.right - rect.left, rect.bottom - rect.top
    hdc = user32.GetWindowDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mdc, bmp)
    if not user32.PrintWindow(hwnd, mdc, 2):
        raise RuntimeError("PRINTWINDOW_FAIL")
    bi = BITMAPINFOHEADER()
    bi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bi.biWidth, bi.biHeight = w, -h
    bi.biPlanes, bi.biBitCount = 1, 32
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
    Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1).save(out)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(hwnd, hdc)
    return w, h


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("r112_island_c3_scene.png")
    hwnd = find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    focus(hwnd)
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    cx = (rect.left + rect.right) // 2
    cy = (rect.top + rect.bottom) // 2
    user32.SetCursorPos(cx, cy)
    time.sleep(0.3)
    # 负 dy 为抬头；分两次避免单次过大被鼠标加速吞掉。
    for _ in range(2):
        user32.mouse_event(MOUSEEVENTF_MOVE, 0, -160, 0, 0)
        time.sleep(0.3)
    size = screenshot(hwnd, out)
    print(f"SAVED {out} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
