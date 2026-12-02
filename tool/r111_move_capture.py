# -*- coding: utf-8 -*-
"""R111：在同一 wheat_c1 实例内前进并抓图，不新开游戏。"""
from __future__ import annotations

import ctypes
import sys
import time
from ctypes import wintypes
from pathlib import Path

from PIL import Image

REPORTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
PREFIX = sys.argv[1] if len(sys.argv) > 1 else "r111_c1_after"
OUT0 = REPORTS / f"{PREFIX}_walk0.png"
OUT1 = REPORTS / f"{PREFIX}_walk1.png"
OUT2 = REPORTS / f"{PREFIX}_walk2.png"

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101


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


def focus(hwnd: int) -> None:
    """把游戏窗口切前台。"""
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
        time.sleep(0.3)
        if attached:
            user32.AttachThreadInput(fg_thread, target_thread, False)


def screenshot(hwnd: int, out: Path) -> tuple[int, int]:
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


def key_w(down: bool) -> None:
    """PostMessage 键盘必须带扫描码；W=0x00570001。"""
    if down:
        user32.PostMessageW(find_window(), WM_KEYDOWN, 0x57, 0x00570001)
    else:
        user32.PostMessageW(find_window(), WM_KEYUP, 0x57, 0xC0570001)


def main() -> int:
    hwnd = find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    focus(hwnd)
    screenshot(hwnd, OUT0)
    print(f"WALK0={OUT0}")
    for seconds, out in ((1.3, OUT1), (1.5, OUT2)):
        key_w(True)
        time.sleep(seconds)
        key_w(False)
        time.sleep(0.7)
        screenshot(hwnd, out)
        print(f"SAVED={out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
