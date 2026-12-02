# -*- coding: utf-8 -*-
"""R154：向 L4D2 控制台粘贴一条命令并抓屏（用于模型在位验证）。"""
from __future__ import annotations

import ctypes
import json
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
import r144_launch_capture as cap  # noqa: E402

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "reports" / "r154_console.png"

user32 = ctypes.windll.user32
VK_CONTROL = 0x11
VK_V = 0x56
VK_RETURN = 0x0D
VK_OEM_3 = 0xC0


def key(vk: int, up: bool = False) -> None:
    """发送一次按键/抬键。"""
    user32.keybd_event(vk, 0, 2 if up else 0, 0)


def main() -> int:
    """打开控制台、粘贴命令、回车、抓图。"""
    hwnd = cap.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    cap.focus(hwnd)
    time.sleep(0.3)
    key(VK_OEM_3); time.sleep(0.05); key(VK_OEM_3, True)
    time.sleep(0.4)
    key(VK_CONTROL); key(VK_V); key(VK_V, True); key(VK_CONTROL, True)
    time.sleep(0.4)
    key(VK_RETURN); time.sleep(0.05); key(VK_RETURN, True)
    time.sleep(1.2)
    size = cap.screenshot(hwnd, OUT)
    print(json.dumps({"out": str(OUT), "size": size}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
