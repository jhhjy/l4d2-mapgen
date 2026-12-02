# -*- coding: utf-8 -*-
"""R236：对比游戏窗口线程桌面与当前线程桌面。"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
from r126_capture import find_window

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
UOI_NAME = 2


def desk_name(hdesk: int) -> str:
    """取桌面对象名。"""
    buf = ctypes.create_unicode_buffer(256)
    need = wintypes.DWORD()
    if not user32.GetUserObjectInformationW(hdesk, UOI_NAME, buf, 256, ctypes.byref(need)):
        return "<err>"
    return buf.value


def main() -> None:
    """输出桌面信息。"""
    hwnd = find_window()
    pid = wintypes.DWORD()
    tid = user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    print("hwnd", hwnd, "pid", pid.value, "tid", tid)
    gdesk = user32.GetThreadDesktop(tid) if tid else 0
    cdesk = user32.GetThreadDesktop(kernel32.GetCurrentThreadId())
    print("game_desk", gdesk, desk_name(gdesk))
    print("cur_desk", cdesk, desk_name(cdesk))
    fg = user32.GetForegroundWindow()
    ftid = user32.GetWindowThreadProcessId(fg, ctypes.byref(pid))
    print("fg", fg, "title", end=" ")
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(fg, buf, 256)
    print(buf.value, "desk", desk_name(user32.GetThreadDesktop(ftid)))


if __name__ == "__main__":
    main()
