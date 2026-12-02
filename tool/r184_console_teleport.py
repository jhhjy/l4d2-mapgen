# R184：进图后用控制台把玩家传送到楼梯脚/台面，只用于取证，不改 BSP。
# 关键点：启动参数里的 +setpos 在玩家实体生成前执行，实测无效；
# 必须等 Map 行出现、场景稳定后，再打开控制台逐条发送。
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
MAP = os.environ.get("R184_MAP", "maze_route_shape")
POS = os.environ.get("R184_POS", "2360 1200 32")
ANG = os.environ.get("R184_ANG", "0 90 0")
TAG = os.environ.get("R184_TAG", "stairfoot")
BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
)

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
    """发扫描码按键，用于 ~ 和回车。"""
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
        [str(cap.EXE), "-novid", "-condebug", "-windowed", "-w", "1280",
         "-h", "720", "-nogameoverlay", "+cl_showpos", "1", "+map", MAP],
        cwd=str(cap.GAME_DIR),
    )
    try:
        hwnd = 0
        for _ in range(120):
            hwnd = cap.find_window()
            if hwnd:
                break
            if proc.poll() is not None:
                print(f"GAME_EXITED_EARLY={proc.returncode}")
                return 3
            time.sleep(0.6)
        if not hwnd:
            print("NO_GAME_WINDOW")
            return 2
        if not cap.wait_map():
            print("MAP_LINE_WAIT_FAIL")
            return 4
        time.sleep(float(os.environ.get("R184_WARMUP", "12")))
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        bad = [p for p in BAD if p in text]
        print(f"CONSOLE_BYTES={cap.LOG.stat().st_size} BAD={bad}")
        if bad:
            print("CONSOLE_ERROR_ABORT")
            return 5
        cap.focus(hwnd)
        time.sleep(0.4)
        # 打开控制台；先只读 console 确认无 BAD 才输入。
        key_event(0xC0)
        key_event(0xC0, up=True)
        time.sleep(0.5)
        send_command("sv_cheats 1")
        send_command(f"setpos {POS}")
        send_command(f"setang {ANG}")
        send_command("cl_showpos 1")
        key_event(0xC0)
        key_event(0xC0, up=True)
        time.sleep(3.0)
        cap.screenshot(hwnd, REPORTS / f"r184_route_{TAG}.png")
        # 只保留游戏窗口截图；不抓桌面。
        import shutil
        shutil.copyfile(cap.LOG, REPORTS / f"r184_route_{TAG}.log")
        print(f"SAVED r184_route_{TAG}.png")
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
