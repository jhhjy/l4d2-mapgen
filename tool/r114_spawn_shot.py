# -*- coding: utf-8 -*-
"""R114：出生点固定视角截图，只抓 L4D2 窗口，不抓桌面。

流程：
1. 找游戏窗口并切前台；
2. 把鼠标移到窗口中心，向上抬两次，看到墙面上半部；
3. PrintWindow 输出 1280×720。
不发送键盘，不依赖 setpos/控制台。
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
    """优先找 Direct3D 窗口，找不到再按标题匹配。"""
    hwnd = user32.FindWindowW(None, "Left 4 Dead 2 - Direct3D 9")
    if hwnd:
        return hwnd
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _):
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(hwnd, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append(hwnd)
        return True

    user32.EnumWindows(callback, 0)
    return found[0] if found else 0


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
        time.sleep(0.3)
        if attached:
            user32.AttachThreadInput(fg_thread, target_thread, False)
    return user32.GetForegroundWindow() == hwnd


def screenshot(hwnd: int, out: Path) -> tuple[int, int]:
    """PrintWindow 只读游戏窗口像素，输出 1280×720。"""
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
    im = Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1)
    if (w, h) != (1280, 720):
        im = im.resize((1280, 720), Image.Resampling.LANCZOS)
    im.save(out)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(hwnd, hdc)
    return 1280, 720


def main() -> int:
    """argv[1]=输出路径；抬头后截图。"""
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("r114_spawn.png")
    moves = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    hwnd = 0
    for _ in range(40):
        hwnd = find_window()
        if hwnd:
            break
        time.sleep(0.2)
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
    # moves>0 才抬头；默认 0 保留出生点地面/墙面视野，便于对照低位补光。
    for _ in range(moves):
        user32.mouse_event(MOUSEEVENTF_MOVE, 0, -160, 0, 0)
        time.sleep(0.3)
    size = screenshot(hwnd, out)
    print(f"SAVED {out} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
