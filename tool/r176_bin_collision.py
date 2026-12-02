# -*- coding: utf-8 -*-
"""R176：metro_c1 垃圾桶 solid 6 走位碰撞回归。

流程：进图 -> 读 console 确认无 BAD -> 按 W 接管 -> 记录起点
-> 左转对准桶 -> 连按两段 W -> 截图看是否被桶挡住。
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


def center_cursor(hwnd):
    """光标归中，避免焦点偏移导致视角漂移。"""
    rect = ctypes.wintypes.RECT()
    ctypes.windll.user32.GetClientRect(hwnd, ctypes.byref(rect))
    pt = ctypes.wintypes.POINT(rect.right // 2, rect.bottom // 2)
    ctypes.windll.user32.ClientToScreen(hwnd, ctypes.byref(pt))
    ctypes.windll.user32.SetCursorPos(pt.x, pt.y)


def hold_w(ms: int):
    """用 PostMessage 发带扫描码的 W；keybd_event 在失焦窗口会丢键。"""
    hwnd = cap.find_window()
    cap.user32.PostMessageW(hwnd, 0x0100, 0x57, 0x00570001)
    time.sleep(ms / 1000)
    cap.user32.PostMessageW(hwnd, 0x0101, 0x57, 0xC0570001)


def close(proc):
    """关闭游戏进程。"""
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()


def main() -> int:
    """执行碰撞回归并保存证据。"""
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
        time.sleep(12.0)
        # 先在无按键状态读 console，遵守“先确认日志再键控”。
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        bad = [p for p in BAD if p in text]
        print(f"CONSOLE_BYTES={cap.LOG.stat().st_size} BAD={bad}")
        if bad:
            shutil.copyfile(cap.LOG, REPORTS / "r176_console_bad.log")
            return 6

        center_cursor(hwnd)
        time.sleep(0.3)
        cap.focus(hwnd)
        time.sleep(1.0)
        hold_w(220)  # 结束开场镜头
        time.sleep(1.5)
        cap.focus(hwnd)
        cap.screenshot(hwnd, REPORTS / "r176_bin_collision_before.png")
        print("SHOT before")

        # 左转约 14°，正对桶；再向前走两段。
        cap.move_mouse(-80, 0)
        time.sleep(0.5)
        cap.focus(hwnd)
        hold_w(1800)
        time.sleep(1.2)
        cap.focus(hwnd)
        cap.screenshot(hwnd, REPORTS / "r176_bin_collision_walk1.png")
        print("SHOT walk1")

        cap.focus(hwnd)
        hold_w(1000)
        time.sleep(1.0)
        cap.focus(hwnd)
        cap.screenshot(hwnd, REPORTS / "r176_bin_collision_walk2.png")
        print("SHOT walk2")

        shutil.copyfile(cap.LOG, REPORTS / "r176_console_final.log")
        print(f"CONSOLE_COPIED={REPORTS / 'r176_console_final.log'}")
        return 0
    finally:
        close(proc)


if __name__ == "__main__":
    raise SystemExit(main())
