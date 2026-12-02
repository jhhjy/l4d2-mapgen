# -*- coding: utf-8 -*-
"""R236：切到游戏所在桌面，验证按键是否生效。"""
from __future__ import annotations

import ctypes
import time
from ctypes import wintypes
from pathlib import Path

import r144_launch_capture as cap
from r126_capture import screenshot
from r236_vk_test import tap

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
        return "<err>"
    return buf.value


def main() -> int:
    """切桌面并发 ESC。"""
    hwnd = cap.find_window()
    pid = wintypes.DWORD()
    tid = user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    gd = user32.GetThreadDesktop(tid)
    od = user32.OpenInputDesktop(0, False, DESKTOP_READOBJECTS | DESKTOP_SWITCHDESKTOP)
    print("game_desk", gd, name(gd), "old_input", od, name(od))
    ok = user32.SwitchDesktop(gd)
    print("switch_game", ok, ctypes.get_last_error())
    time.sleep(1.0)
    cap.focus(hwnd)
    time.sleep(0.5)
    tap(0x1B)
    time.sleep(1.5)
    out = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r236_after_switch_esc.png")
    screenshot(hwnd, out)
    print("SAVED", out, "old_input", od)
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
