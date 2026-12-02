# -*- coding: utf-8 -*-
"""R236：用 SendInput 扫描码向已载入的游戏发送控制台命令并取证。"""
from __future__ import annotations

import ctypes
import time
from ctypes import wintypes
from pathlib import Path

import r144_launch_capture as cap
from r126_capture import screenshot

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
KEYEVENTF_UNICODE = 0x0004


class KEYBDINPUT(ctypes.Structure):
    """SendInput 键盘结构。"""
    _fields_ = [
        ("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_ulonglong),
    ]


class _INPUTUNION(ctypes.Union):
    """键盘输入联合体。"""
    _fields_ = [("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    """SendInput 输入结构。"""
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


def key_event(vk: int, up: bool = False) -> None:
    """按扫描码发送按键。"""
    scan = ctypes.windll.user32.MapVirtualKeyW(vk, 0)
    flags = KEYEVENTF_SCANCODE | (KEYEVENTF_KEYUP if up else 0)
    inp = INPUT(type=1, u=_INPUTUNION(ki=KEYBDINPUT(0, scan, flags, 0, 0)))
    ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def type_text(text: str) -> None:
    """逐字符发 Unicode。"""
    for ch in text:
        for up in (False, True):
            flags = KEYEVENTF_UNICODE | (KEYEVENTF_KEYUP if up else 0)
            inp = INPUT(type=1, u=_INPUTUNION(ki=KEYBDINPUT(0, ord(ch), flags, 0, 0)))
            ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
            time.sleep(0.006)


def send_command(text: str) -> None:
    """输入一条控制台命令并回车。"""
    type_text(text)
    time.sleep(0.12)
    key_event(0x0D)
    key_event(0x0D, up=True)
    time.sleep(0.35)


def main() -> int:
    """发送测试命令、设机位并截图。"""
    hwnd = cap.find_window()
    print("HWND", hwnd)
    if not hwnd:
        return 2
    cap.focus(hwnd)
    time.sleep(0.4)
    key_event(0xC0)
    key_event(0xC0, up=True)
    time.sleep(0.5)
    send_command("echo R236_SENDINPUT_OK")
    send_command("sv_cheats 1")
    send_command("setpos -4100 -4100 250")
    send_command("setang 0 315 0")
    send_command("cl_showpos 1")
    key_event(0xC0)
    key_event(0xC0, up=True)
    time.sleep(3.0)
    out = ROOT / "reports" / "r236_c2_sendpos_test.png"
    screenshot(hwnd, out)
    print("SAVED", out)
    print("TAIL", cap.LOG.read_text(encoding="utf-8", errors="ignore")[-1200:])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
