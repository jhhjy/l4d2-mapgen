# -*- coding: utf-8 -*-
"""R111：启动 wheat_c1，抓取出生点与轻微俯视的 1280×720 游戏窗口截图。
只抓游戏窗口，不抓桌面；截图前后不切菜单。"""
from __future__ import annotations

import ctypes
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

from PIL import Image

GAME_DIR = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
EXE = GAME_DIR / "left4dead2.exe"
LOG = GAME_DIR / "left4dead2" / "console.log"
REPORTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
PREFIX = sys.argv[1] if len(sys.argv) > 1 else "r111_c1"
OUT_SPAWN = REPORTS / f"{PREFIX}_spawn.png"
OUT_DOWN = REPORTS / f"{PREFIX}_down.png"

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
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
    """只找 L4D2 的 D3D 游戏窗口。"""
    return user32.FindWindowW(None, "Left 4 Dead 2 - Direct3D 9")


def focus(hwnd: int) -> bool:
    """把游戏窗口切到前台，不操作其他窗口内容。"""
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


def move_mouse(dx: int, dy: int) -> None:
    """系统相对鼠标事件；正 dy 为向下看。"""
    user32.mouse_event(MOUSEEVENTF_MOVE, dx, dy, 0, 0)
    time.sleep(0.15)


def screenshot(hwnd: int, out: Path) -> tuple[int, int]:
    """PrintWindow 只读游戏窗口像素，避免桌面叠层和隐私。"""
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


def wait_map(hwnd: int) -> bool:
    """等待本次 console.log 出现 wheat_c1 地图行。"""
    for _ in range(110):
        if LOG.exists():
            text = LOG.read_text(encoding="utf-8", errors="ignore")
            if "Map: wheat_c1" in text:
                return True
        time.sleep(0.6)
    return False


def main() -> int:
    if find_window():
        print("GAME_ALREADY_RUNNING")
        return 2
    if LOG.exists():
        LOG.unlink()
    subprocess.Popen([
        str(EXE), "-novid", "-condebug", "-windowed", "-w", "1280", "-h", "720",
        "+map", "wheat_c1",
    ], cwd=str(GAME_DIR))
    hwnd = 0
    for _ in range(100):
        hwnd = find_window()
        if hwnd:
            break
        time.sleep(0.6)
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 3
    time.sleep(2.0)
    focus(hwnd)
    if not wait_map(hwnd):
        print("MAP_LINE_WAIT_FAIL")
        return 4
    # Map 日志行先于载入完成；多等一会儿，避免抓到加载页或黑场。
    time.sleep(14.0)
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    user32.SetCursorPos((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
    time.sleep(0.3)
    size1 = screenshot(hwnd, OUT_SPAWN)
    print(f"SPAWN={OUT_SPAWN} {size1[0]}x{size1[1]}")
    # 轻微向下看两次，让田面进入画面；不去拉菜单。
    for _ in range(2):
        move_mouse(0, 55)
    time.sleep(0.5)
    size2 = screenshot(hwnd, OUT_DOWN)
    print(f"DOWN={OUT_DOWN} {size2[0]}x{size2[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
