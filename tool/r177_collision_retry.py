# -*- coding: utf-8 -*-
"""R177：重试 metro_c1 垃圾桶 solid 6 的真实走位阻挡。

R176 的 PostMessage W 曾把镜头切入开发相机区；本轮改为：
进图后等 35 秒让开场镜头完全结束 -> 读 console 无 BAD -> 物理键发 W
（带扫描码 0x11）-> 前后 showpos 对比位置。
"""
from __future__ import annotations

import ctypes
import shutil
import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
)
VK_W = 0x57
SCAN_W = 0x11


def center_cursor(hwnd):
    """光标归中，防止焦点偏移导致转头。"""
    rect = ctypes.wintypes.RECT()
    ctypes.windll.user32.GetClientRect(hwnd, ctypes.byref(rect))
    pt = ctypes.wintypes.POINT(rect.right // 2, rect.bottom // 2)
    ctypes.windll.user32.ClientToScreen(hwnd, ctypes.byref(pt))
    ctypes.windll.user32.SetCursorPos(pt.x, pt.y)


def hold_w(ms: int):
    """物理键 W，带扫描码；避免 PostMessage 被当成控制台输入。"""
    ctypes.windll.user32.keybd_event(VK_W, SCAN_W, 0, 0)
    time.sleep(ms / 1000)
    ctypes.windll.user32.keybd_event(VK_W, SCAN_W, 2, 0)


def close(proc):
    """关游戏。"""
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()


def main() -> int:
    """等待开场结束后走位并截图。"""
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
         "-h", "720", "+cl_showpos", "1", "+map", "metro_c1"],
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
        cap.wait_map()
        # 关键：等过开场镜头；R176 在 12 秒时按键，镜头还在相机序列。
        time.sleep(35.0)
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        bad = [p for p in BAD if p in text]
        print(f"CONSOLE_BYTES={cap.LOG.stat().st_size} BAD={bad}")
        if bad:
            shutil.copyfile(cap.LOG, REPORTS / "r177_console_bad.log")
            return 6

        center_cursor(hwnd)
        time.sleep(0.3)
        cap.focus(hwnd)
        time.sleep(1.0)
        cap.screenshot(hwnd, REPORTS / "r177_bin_before.png")
        print("SHOT before")

        # 左转约 14°，正对桶。
        cap.move_mouse(80, 0)
        time.sleep(0.6)
        cap.focus(hwnd)
        hold_w(2200)
        time.sleep(1.5)
        cap.focus(hwnd)
        cap.screenshot(hwnd, REPORTS / "r177_bin_walk1.png")
        print("SHOT walk1")

        cap.focus(hwnd)
        hold_w(1200)
        time.sleep(1.0)
        cap.focus(hwnd)
        cap.screenshot(hwnd, REPORTS / "r177_bin_walk2.png")
        print("SHOT walk2")

        shutil.copyfile(cap.LOG, REPORTS / "r177_console_final.log")
        print(f"CONSOLE_COPIED={REPORTS / 'r177_console_final.log'}")
        return 0
    finally:
        close(proc)


if __name__ == "__main__":
    raise SystemExit(main())

