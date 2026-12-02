# R180：列出 L4D2 启动后的顶层窗口，确认 `-console` 是独立控制台窗口还是游戏内覆盖层。
from __future__ import annotations

import ctypes
import subprocess
import time
from ctypes import wintypes
from pathlib import Path

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
EXE = GAME / "left4dead2.exe"

user32 = ctypes.windll.user32
EnumWindows = user32.EnumWindows
EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def main() -> int:
    proc = subprocess.Popen(
        [str(EXE), "-novid", "-console", "-condebug", "-windowed", "-w", "1280",
         "-h", "720", "+map", "maze_route_test"],
        cwd=str(GAME),
    )
    time.sleep(15)
    print("PROC", proc.pid, "POLL", proc.poll())
    items = []

    def cb(hwnd, _):
        n = user32.GetWindowTextLengthW(hwnd)
        title = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, title, n + 1)
        cls = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, cls, 256)
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if user32.IsWindowVisible(hwnd) and title.value:
            items.append((hwnd, pid.value, cls.value, title.value))
        return True

    EnumWindows(EnumWindowsProc(cb), 0)
    for it in items:
        print(it)
    proc.terminate()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
