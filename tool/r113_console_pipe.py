# -*- coding: utf-8 -*-
"""R113：向带 -console 的 L4D2 进程控制台输入缓冲区写命令。

用途：键盘注入无法稳定打开游戏内控制台时，AttachConsole(pid) 后
用 WriteConsoleInputW 直接写入字符和回车，执行 stringtabledictionary / quit。
本脚本不修改 BSP，只发送控制台命令。
"""
from __future__ import annotations

import ctypes
import sys
import time
from ctypes import wintypes

kernel32 = ctypes.windll.kernel32

STD_INPUT_HANDLE = -10
KEY_EVENT = 0x0001
RIGHT_ALT_PRESSED = 0x0001


class KEY_EVENT_RECORD(ctypes.Structure):
    _fields_ = [
        ("bKeyDown", wintypes.BOOL),
        ("wRepeatCount", wintypes.WORD),
        ("wVirtualKeyCode", wintypes.WORD),
        ("wVirtualScanCode", wintypes.WORD),
        ("UnicodeChar", wintypes.WCHAR),
        ("dwControlKeyState", wintypes.DWORD),
    ]


class EVENT_UNION(ctypes.Union):
    _fields_ = [("KeyEvent", KEY_EVENT_RECORD)]


class INPUT_RECORD(ctypes.Structure):
    _fields_ = [
        ("EventType", wintypes.WORD),
        ("Event", EVENT_UNION),
    ]


def make_key(char: str) -> INPUT_RECORD:
    """构造一个按键事件；字符走 UnicodeChar，Enter 额外带 VK_RETURN。"""
    rec = INPUT_RECORD()
    rec.EventType = KEY_EVENT
    rec.Event.KeyEvent.bKeyDown = True
    rec.Event.KeyEvent.wRepeatCount = 1
    rec.Event.KeyEvent.wVirtualKeyCode = 0x0D if char == "\n" else 0
    rec.Event.KeyEvent.wVirtualScanCode = 0
    rec.Event.KeyEvent.UnicodeChar = "\r" if char == "\n" else char
    rec.Event.KeyEvent.dwControlKeyState = 0
    return rec


def send_line(pid: int, text: str) -> None:
    """附加到目标控制台，写入一行命令并回车，然后分离。"""
    # 当前 Python 由 PowerShell 启动时自带控制台；必须先分离，否则
    # AttachConsole 会返回 ERROR_ACCESS_DENIED(5)。
    kernel32.FreeConsole()
    if not kernel32.AttachConsole(pid):
        raise RuntimeError(f"AttachConsole failed, GetLastError={kernel32.GetLastError()}")
    try:
        handle = kernel32.GetStdHandle(STD_INPUT_HANDLE)
        if not handle:
            raise RuntimeError("GetStdHandle(STD_INPUT_HANDLE) failed")
        records = [make_key(ch) for ch in text] + [make_key("\n")]
        arr = (INPUT_RECORD * len(records))(*records)
        written = wintypes.DWORD(0)
        ok = kernel32.WriteConsoleInputW(handle, arr, len(records), ctypes.byref(written))
        if not ok:
            raise RuntimeError(f"WriteConsoleInputW failed, GetLastError={kernel32.GetLastError()}")
        print(f"WROTE {written.value} records: {text}")
    finally:
        kernel32.FreeConsole()


def main() -> int:
    """argv[1]=pid，argv[2:] 依次发送命令。"""
    if len(sys.argv) < 3:
        print("USAGE: r113_console_pipe.py <pid> <command> [command...]")
        return 3
    pid = int(sys.argv[1])
    for command in sys.argv[2:]:
        send_line(pid, command)
        time.sleep(0.8)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
