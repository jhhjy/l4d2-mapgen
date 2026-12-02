# -*- coding: utf-8 -*-
"""R240：wheat_c2 终包实拍；使用 R184 已验证的 SendInput 控制台通道。"""
from __future__ import annotations

import atexit
import ctypes
import shutil
import subprocess
import time
from ctypes import wintypes
from pathlib import Path

import r144_launch_capture as cap
import r108_post_console as pc

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = "wheat_c2"
cap.MAP = MAP  # wait_map 读取模块级 MAP；不设置会一直等默认图而误报载入失败。
GAME = cap.GAME_DIR / "left4dead2"
BSP = GAME / "maps" / "wheat_c2.bsp"
BSP_TMP = BSP.with_suffix(".bsp.r240tmp")
SCRIPT = GAME / "scripts" / "vscripts" / "r88_weather_wheat_c2.nut"
SCRIPT_TMP = SCRIPT.with_suffix(".nut.r240tmp")
MOVED: list[tuple[Path, Path]] = []

KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
KEYEVENTF_UNICODE = 0x0004


class KEYBDINPUT(ctypes.Structure):
    """SendInput 键盘结构；控制台文本用 Unicode，热键用扫描码。"""
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_ulonglong)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


def key_event(vk: int, up: bool = False) -> None:
    """发送带扫描码的按键，用于 ~ 和回车。"""
    scan = ctypes.windll.user32.MapVirtualKeyW(vk, 0)
    flags = KEYEVENTF_SCANCODE | (KEYEVENTF_KEYUP if up else 0)
    inp = INPUT(type=1, u=_INPUTUNION(ki=KEYBDINPUT(0, scan, flags, 0, 0)))
    ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def type_text(text: str) -> None:
    """逐字符发 Unicode，避免依赖键盘布局。"""
    for ch in text:
        for up in (False, True):
            flags = KEYEVENTF_UNICODE | (KEYEVENTF_KEYUP if up else 0)
            inp = INPUT(type=1, u=_INPUTUNION(ki=KEYBDINPUT(0, ord(ch), flags, 0, 0)))
            ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
            time.sleep(0.006)


def send_command(text: str) -> None:
    """在已打开的控制台里输入一条命令并回车。"""
    type_text(text)
    time.sleep(0.12)
    key_event(0x0D)
    key_event(0x0D, up=True)
    time.sleep(0.35)


def restore() -> None:
    """恢复临时移走的 loose BSP/脚本，避免留下半安装状态。"""
    for original, temporary in MOVED:
        if original.exists():
            original.unlink()
        if temporary.exists():
            temporary.rename(original)


atexit.register(restore)


def move_loose() -> None:
    """把 loose 文件移开，强制游戏只从 wheat_campaign.vpk 读取。"""
    for original, temporary in ((BSP, BSP_TMP), (SCRIPT, SCRIPT_TMP)):
        if original.exists():
            if temporary.exists():
                temporary.unlink()
            original.rename(temporary)
            MOVED.append((original, temporary))


def main() -> int:
    """启动、等图、读 console、发送机位、截图、关闭并恢复 loose 文件。"""
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
    move_loose()
    if cap.LOG.exists():
        cap.LOG.unlink()
    subprocess.Popen([
        str(cap.EXE), "-novid", "-condebug", "-windowed", "-w", "1280", "-h", "720",
        "-nogameoverlay", "+cl_showpos", "1", "+map", MAP,
    ], cwd=str(cap.GAME_DIR))
    hwnd = 0
    for _ in range(120):
        hwnd = cap.find_window()
        if hwnd:
            break
        time.sleep(0.6)
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    if not cap.wait_map():
        print("MAP_LINE_WAIT_FAIL")
        return 3
    time.sleep(14.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    # 先读 console 再键控；stringtable 既有发布警告单独记录，其余载入错误一律中止。
    known = [x for x in cap.console_errors(text) if "missing stringtable dictionary" in x]
    bad = [x for x in cap.console_errors(text) if "missing stringtable dictionary" not in x]
    print("PRE_BAD", bad, "KNOWN_WARN", known)
    if bad:
        print("CONSOLE_ERROR_ABORT")
        return 4

    cap.focus(hwnd)
    time.sleep(0.4)
    # R108 验证过 PostMessage + F10 控制台：绕开前台键盘注入失效，直接发 WM_CHAR。
    pc.toggle(hwnd)
    # 玩家出生点 6200,6200,551；用零重力+无参数 noclip 固定到田面上方 381 单位，
    # 俯角 8° 看开阔麦田，队友留在地面以下视野外。仅取证，不改地图。
    for cmd in ("sv_cheats 1", "sv_gravity 0", "noclip", "setpos 2000 2000 900", "setang 8 0 0", "cl_showpos 1"):
        for ch in cmd:
            pc.type_char(hwnd, ch)
        pc.key(hwnd, 0x0D)
        time.sleep(0.35)
    pc.toggle(hwnd)
    time.sleep(2.5)

    out = ROOT / "reports" / "r240_wheat_c2_rain_field.png"
    size = cap.screenshot(hwnd, out)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    shutil.copy2(cap.LOG, ROOT / "reports" / "r240_wheat_c2_final_console.log")
    print("SIZE", size, "CONSOLE_BYTES", len(text))
    print("MAP", text.count("Map: wheat_c2"), "EXTENTS", text.count("Map coordinate extents"),
          "FATAL", text.count("FATAL ERROR"))
    print("NEW_RAIN", text.count("[r88 wheat_c2]"), "STORM", text.count("[r88 wheat_c2 storm]"),
          "LEGACY", text.count("[r88 weather]"))
    print("BAD", cap.console_errors(text))
    print("SAVED", out)
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
