# R183：用真实键盘 SendInput 按住 W，验证客户端输入能否驱动角色移动。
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
MAP = os.environ.get("R183_MAP", "maze_route_shape_walk")
HOLD = float(os.environ.get("R183_HOLD", "10"))
BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
)

KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008


class KEYBDINPUT(ctypes.Structure):
    """SendInput 键盘结构，用扫描码而不是虚拟键，避免游戏只认原始输入。"""
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_ulonglong)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


def key_event(vk: int, up: bool) -> None:
    """发一个扫描码按键事件；up=True 表示抬起。"""
    scan = ctypes.windll.user32.MapVirtualKeyW(vk, 0)
    flags = KEYEVENTF_SCANCODE | (KEYEVENTF_KEYUP if up else 0)
    inp = INPUT(type=1, u=_INPUTUNION(ki=KEYBDINPUT(0, scan, flags, 0, 0)))
    ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def main() -> int:
    # 先确认没有残留游戏窗口，避免截到旧图。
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
        cap.wait_map()
        time.sleep(8.0)
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        bad = [p for p in BAD if p in text]
        print(f"CONSOLE_BYTES={cap.LOG.stat().st_size} BAD={bad}")
        if bad:
            print("CONSOLE_ERROR_ABORT")
            return 4
        # 只读 console 确认无 BAD 之后才按键。
        cap.focus(hwnd)
        time.sleep(0.6)
        # 可选：先横移鼠标转向。L4D2 默认 m_yaw=0.022，2600 计数约 57 度。
        turn = int(os.environ.get("R183_TURN", "0"))
        if turn:
            cap.move_mouse(turn, 0)
            time.sleep(0.5)
        cap.screenshot(hwnd, REPORTS / "r183_keywalk_before.png")
        key_event(0x57, up=False)  # W 按下
        time.sleep(HOLD)
        key_event(0x57, up=True)   # W 抬起
        time.sleep(0.6)
        cap.screenshot(hwnd, REPORTS / "r183_keywalk_after.png")
        print("SAVED", REPORTS / "r183_keywalk_before.png")
        print("SAVED", REPORTS / "r183_keywalk_after.png")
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
