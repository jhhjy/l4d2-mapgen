# -*- coding: utf-8 -*-
"""R110：启动 metro_c2、抬头取天花板基线，并用 PrintWindow 抓取。
不切菜单、不录桌面；游戏窗口独立抓取。"""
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
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r110_c2_before_ceiling.png")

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
    """只找 D3D 游戏窗口。"""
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
    """使用系统相对鼠标事件抬头；部分构建只认 raw input，这里用 mouse_event。"""
    user32.mouse_event(MOUSEEVENTF_MOVE, dx, dy, 0, 0)
    time.sleep(0.12)


def key_w(down: bool) -> None:
    """PostMessage 键盘消息必须带扫描码，W=0x00570001。"""
    if down:
        user32.PostMessageW(find_window(), WM_KEYDOWN, 0x57, 0x00570001)
    else:
        user32.PostMessageW(find_window(), WM_KEYUP, 0x57, 0xC0570001)


def screenshot(hwnd: int, out: Path) -> tuple[int, int]:
    """PrintWindow 只抓游戏窗口像素，避免桌面隐私。"""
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
    """等待日志出现本次 metro_c2 地图载入行。"""
    for _ in range(100):
        if LOG.exists():
            text = LOG.read_text(encoding="utf-8", errors="ignore")
            if "Map: metro_c2" in text:
                return True
        time.sleep(0.6)
    return False


def main() -> int:
    if not find_window():
        subprocess.Popen([
            str(EXE), "-novid", "-condebug", "-windowed", "-w", "1280", "-h", "720", "+map", "metro_c2",
        ], cwd=str(GAME_DIR))
    hwnd = 0
    for _ in range(90):
        hwnd = find_window()
        if hwnd:
            break
        time.sleep(0.6)
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    time.sleep(2.0)
    focus(hwnd)
    if not wait_map(hwnd):
        print("MAP_LINE_WAIT_FAIL")
        return 3
    # Map 日志行早于真正结束载入，等 12 秒再取画面，避免把加载页当证据。
    time.sleep(12.0)
    # 先把鼠标放到窗口中心，再向上抬头，避免光标在屏幕边缘。
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    user32.SetCursorPos((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
    for _ in range(3):
        move_mouse(0, -110)
    time.sleep(0.5)
    rect2 = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect2))
    print(f"WINDOW_RECT={rect2.left},{rect2.top},{rect2.right},{rect2.bottom} SIZE={rect2.right-rect2.left}x{rect2.bottom-rect2.top}")
    size = screenshot(hwnd, OUT)
    print(f"SAVED {OUT} {size[0]}x{size[1]}")
    # 保持游戏打开，方便本轮继续微调视角；结束时单独关闭。
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
