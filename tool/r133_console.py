# -*- coding: utf-8 -*-
"""R133：向 L4D2 控制台发送任意命令，便于从主菜单重开地图。"""
import sys
import time

from r126_capture import find_window, focus
from r133_setscene import tap, type_text, VK_OEM_3, VK_RETURN


def main() -> int:
    """打开控制台，依次输入 argv 中的命令。"""
    cmds = sys.argv[1:]
    hwnd = find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    focus(hwnd)
    time.sleep(0.3)
    tap(VK_OEM_3, 0x29)
    time.sleep(0.8)
    for cmd in cmds:
        type_text(cmd)
        tap(VK_RETURN, 0x1C)
        time.sleep(0.6)
    tap(VK_OEM_3, 0x29)
    time.sleep(0.8)
    print("SENT", cmds)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
