# -*- coding: utf-8 -*-
"""R144：启动 maze_c3，先读 console 确认无报错，再抬视角并抓出生室基线。

只截游戏窗口，不切菜单、不录桌面。
"""
from __future__ import annotations

import ctypes
import subprocess
import sys
import threading
import time
from ctypes import wintypes
from pathlib import Path

from PIL import Image

GAME_DIR = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
EXE = GAME_DIR / "left4dead2.exe"
LOG = GAME_DIR / "left4dead2" / "console.log"
MAP = sys.argv[1] if len(sys.argv) > 1 else "maze_c3"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r144_maze_c3_before.png")

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
MOUSEEVENTF_MOVE = 0x0001
KNOWN_OK = (
    "Invalid counterterrorist spawnpoint",
    "No Steam logon",
    "Host_NewGame",
    "Map: ",
    "game/dlls/server",
)


class BITMAPINFOHEADER(ctypes.Structure):
    """PrintWindow 需要的位图头。"""
    _fields_ = [
        ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


def find_window() -> int:
    """只找 D3D 游戏窗口；标题变了就退回所有含 Left 4 Dead 2 的顶层窗口。"""
    hwnd = user32.FindWindowW(None, "Left 4 Dead 2 - Direct3D 9")
    if hwnd:
        return hwnd
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(h, _):
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append(h)
        return True

    user32.EnumWindows(callback, 0)
    return found[0] if found else 0


def focus(hwnd: int) -> bool:
    """把游戏窗口切到前台，不碰其他窗口内容。"""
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
    """相对鼠标事件抬视角。"""
    user32.mouse_event(MOUSEEVENTF_MOVE, dx, dy, 0, 0)
    time.sleep(0.12)


def is_hung(hwnd: int) -> bool:
    """窗口是否「无响应」。

    R337 实测教训：刚载完图的游戏窗口可能短暂无响应，此时 PrintWindow 会
    一直等窗口处理 WM_PRINT，脚本就永久卡死（R337 smoke 卡了 9 分钟才被人工终止）。
    所以在截图前必须先探一次响应状态。
    """
    try:
        return bool(user32.IsHungAppWindow(hwnd))
    except Exception:
        return False


def wait_responsive(hwnd: int, timeout_s: float = 25.0) -> bool:
    """等窗口恢复响应；超时返回 False。"""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if not is_hung(hwnd) and user32.IsWindow(hwnd):
            return True
        time.sleep(0.5)
    return False


def screenshot(hwnd: int, out: Path, timeout_s: float = 20.0) -> tuple[int, int]:
    """PrintWindow 只抓游戏窗口像素。

    两道保险，避免 R337 那种无限等待：
    ① 截前探 is_hung，无响应直接抛 WINDOW_HUNG；
    ② 真正抓图放进 daemon 线程，主线程按 timeout_s 硬超时，超时抛 SCREENSHOT_TIMEOUT。
    """
    if is_hung(hwnd):
        raise RuntimeError("WINDOW_HUNG")  # 窗口无响应，连试探都不做，直接交给上层重试

    box: dict = {}

    def _capture() -> None:
        """线程内完成一次 PrintWindow 抓图。"""
        rect = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        w, h = rect.right - rect.left, rect.bottom - rect.top
        hdc = user32.GetWindowDC(hwnd)
        mdc = gdi32.CreateCompatibleDC(hdc)
        bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
        gdi32.SelectObject(mdc, bmp)
        if not user32.PrintWindow(hwnd, mdc, 2):
            # 少数驱动下 PrintWindow 会直接失败，退回抓窗口 DC，仍然不抓整屏
            if not gdi32.BitBlt(mdc, 0, 0, w, h, hdc, 0, 0, 0x00CC0020):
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
        box["size"] = (w, h)

    th = threading.Thread(target=_capture, daemon=True)
    th.start()
    th.join(timeout_s)
    if th.is_alive():
        # 线程仍卡在 PrintWindow：不 join，daemon 线程随进程退出而丢弃
        raise RuntimeError("SCREENSHOT_TIMEOUT")
    if "size" not in box:
        raise RuntimeError("SCREENSHOT_EMPTY")
    return box["size"]


def wait_map() -> bool:
    """等新的 console 出现本图载入行。"""
    for _ in range(100):
        if LOG.exists():
            text = LOG.read_text(encoding="utf-8", errors="ignore")
            if f"Map: {MAP}" in text:
                return True
        time.sleep(0.6)
    return False


def console_errors(text: str) -> list[str]:
    """只报真正影响载入的错误，过滤地图既有出生点噪声。"""
    patterns = (
        "Error reading material",
        "Material not found",
        "not precached",
        "CModelLoader",
        "MapEntity",
        "Engine Error",
        "Leak",
        "classname missing",
        "missing stringtable dictionary",
        "This map is not final",
        "Unable to load",
        "Failed to load",
    )
    return [p for p in patterns if p in text]


def main() -> int:
    """启动、审计 console、抬视角、抓图。"""
    if LOG.exists():
        LOG.unlink()
    if not find_window():
        subprocess.Popen([
            str(EXE), "-novid", "-console", "-condebug", "-windowed", "-w", "1280", "-h", "720",
            "+map", MAP,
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
    if not wait_map():
        print("MAP_LINE_WAIT_FAIL")
        return 3
    # Map 行早于真正载入结束；先等场景稳定，再读 console，确认无错误才键控。
    time.sleep(18.0)
    text = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad = console_errors(text)
    print(f"CONSOLE_BYTES={LOG.stat().st_size if LOG.exists() else 0} BAD={bad}")
    if bad:
        print("CONSOLE_ERROR_ABORT")
        return 4
    focus(hwnd)
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    user32.SetCursorPos((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
    for _ in range(3):
        move_mouse(0, -110)
    time.sleep(0.5)
    size = screenshot(hwnd, OUT)
    print(f"SAVED {OUT} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
