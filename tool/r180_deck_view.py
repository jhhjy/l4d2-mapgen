# R180：进图后把玩家传送到台地中心，分别朝四个方向截图，检查立体台地/楼梯的实际观感。
# 只读 console、确认无 BAD 后才按键；截图仍走 PrintWindow，不抓桌面。
from __future__ import annotations

import ctypes
import os
import subprocess
import time
from ctypes import wintypes
from pathlib import Path

import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
MAP = os.environ.get("R180_MAP", "maze_route_test")
BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
)


class KEYBDINPUT(ctypes.Structure):
    """SendInput 的键盘结构；用扫描码，游戏的控制台才会当真实按键。"""
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_ulonglong)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


def press_vk(vk: int, shift: bool = False) -> None:
    """发扫描码按键；shift 用于下划线等需要组合键的字符。"""
    scan = ctypes.windll.user32.MapVirtualKeyW(vk, 0)
    if shift:
        sscan = ctypes.windll.user32.MapVirtualKeyW(0x10, 0)
        for flags in (0x0008, 0x0008 | 0x0002):
            inp = INPUT(type=1, u=_INPUTUNION(ki=KEYBDINPUT(0, sscan, flags, 0, 0)))
            ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
            time.sleep(0.02)
    for flags in (0x0008, 0x0008 | 0x0002):
        inp = INPUT(type=1, u=_INPUTUNION(ki=KEYBDINPUT(0, scan, flags, 0, 0)))
        ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        time.sleep(0.02)


def tap(vk: int) -> None:
    press_vk(vk)


def type_text(text: str) -> None:
    """逐字符敲入控制台，VkKeyScanW 自动处理大小写和需要 Shift 的符号。"""
    for ch in text:
        vk_shift = ctypes.windll.user32.VkKeyScanW(ord(ch))
        if vk_shift == -1:
            continue
        vk = vk_shift & 0xFF
        press_vk(vk, shift=bool(vk_shift & 0x0100))
        time.sleep(0.01)


def console_cmd(text: str, hwnd: int) -> None:
    """开控制台、输入命令、回车、再关控制台。"""
    cap.focus(hwnd)
    tap(0xC0)
    time.sleep(0.3)
    type_text(text)
    tap(0x0D)
    time.sleep(0.35)
    tap(0xC0)
    time.sleep(0.6)


def main() -> int:
    for _ in range(20):
        if not cap.find_window():
            break
        time.sleep(0.5)
    else:
        print("EXISTING_GAME_WINDOW")
        return 2
    if cap.LOG.exists():
        cap.LOG.unlink()
    proc = subprocess.Popen(
        [str(cap.EXE), "-novid", "-console", "-condebug", "-windowed", "-w", "1280",
         "-h", "720", "-nogameoverlay", "+cl_showpos", "1", "+map", MAP],
        cwd=str(cap.GAME_DIR),
    )
    try:
        for _ in range(120):
            hwnd = cap.find_window()
            if hwnd:
                break
            if proc.poll() is not None:
                print(f"GAME_EXITED_EARLY={proc.returncode}")
                return 3
            time.sleep(0.6)
        else:
            print("NO_GAME_WINDOW")
            return 2
        cap.wait_map()
        time.sleep(8.0)
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        bad = [p for p in BAD if p in text]
        print(f"CONSOLE_BYTES={cap.LOG.stat().st_size} BAD={bad}")
        if bad:
            print("CONSOLE_ERROR_ABORT")
            return 4
        # 读 console 确认无 BAD 之后才键控：先把玩家放上 128 高台地，再四向取景。
        console_cmd("sv_cheats 1", hwnd)
        console_cmd("setpos 2432 1920 160", hwnd)
        for name, yaw in (("n", 0), ("e", 90), ("s", 180), ("w", 270)):
            console_cmd(f"setang {yaw} 0 0", hwnd)
            time.sleep(1.2)
            out = REPORTS / f"r180_deck_{name}.png"
            cap.screenshot(hwnd, out)
            print("SAVED", out)
        console_cmd("setang 45 -8 0", hwnd)
        time.sleep(1.0)
        cap.screenshot(hwnd, REPORTS / "r180_deck_iso.png")
        print("SAVED", REPORTS / "r180_deck_iso.png")
        return 0
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
