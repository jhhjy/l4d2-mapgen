# -*- coding: utf-8 -*-
"""R240：用 PostMessage 的 ~ 键打开控制台，设置高空取证机位；不改地图。"""
from __future__ import annotations

import ctypes
import time

import r108_post_console as pc

user32 = ctypes.windll.user32
WM_KEYDOWN = 0x0100


def main() -> int:
    """只对已运行的游戏窗口发送窗口消息，不依赖前台键盘。"""
    hwnd = pc.find_game_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    # 若上一条窗口消息误开了暂停菜单，先 Esc 回游戏；再开控制台。
    pc.key(hwnd, 0x1B)
    time.sleep(0.8)
    # 0xC0 是 ~；Source 控制台在 keydown 切换，不发送 keyup，避免开了又关。
    user32.PostMessageW(hwnd, WM_KEYDOWN, 0xC0, 0x00010001)
    time.sleep(0.6)
    for cmd in (
        "sv_cheats 1",
        "sv_gravity 0",
        "noclip",
        "setpos 2000 2000 900",
        "setang 8 0 0",
        "cl_showpos 1",
    ):
        for ch in cmd:
            pc.type_char(hwnd, ch)
        pc.key(hwnd, 0x0D)
        time.sleep(0.35)
    user32.PostMessageW(hwnd, WM_KEYDOWN, 0xC0, 0x00010001)
    print("SENT_POST_GRAVE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
