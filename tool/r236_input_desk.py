# -*- coding: utf-8 -*-
"""R236：检查输入桌面与线程桌面是否一致。"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
from r126_capture import find_window

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
UOI_NAME = 2
DESKTOP_SWITCHDESKTOP = 0x0100
DESKTOP_READOBJECTS = 0x0001


def name(h: int) -> str:
    """桌面名。"""
    buf = ctypes.create_unicode_buffer(256)
    need = wintypes.DWORD()
    if not user32.GetUserObjectInformationW(h, UOI_NAME, buf, 256, ctypes.byref(need)):
        return f"<err {ctypes.get_last_error()}>"
    return buf.value


def main() -> None:
    """输出桌面句柄。"""
    hwnd = find_window()
    pid = wintypes.DWORD()
    tid = user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    gd = user32.GetThreadDesktop(tid)
    cd = user32.GetThreadDesktop(kernel32.GetCurrentThreadId())
    ind = user32.OpenInputDesktop(0, False, DESKTOP_READOBJECTS | DESKTOP_SWITCHDESKTOP)
    print("game", hwnd, "desk", gd, name(gd))
    print("cur", cd, name(cd))
    print("input", ind, name(ind))
    print("fg", user32.GetForegroundWindow())
    print("active", user32.GetActiveWindow())
    print("switch_access", user32.SwitchDesktop(ind) if ind else 0, ctypes.get_last_error())


if __name__ == "__main__":
    main()
