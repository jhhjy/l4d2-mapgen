# R177：退后取景，拍全脚底高度的垃圾桶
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
VK_S = 0x53
SCAN_S = 0x1F


def center_cursor(hwnd):
    rect = ctypes.wintypes.RECT()
    ctypes.windll.user32.GetClientRect(hwnd, ctypes.byref(rect))
    pt = ctypes.wintypes.POINT(rect.right // 2, rect.bottom // 2)
    ctypes.windll.user32.ClientToScreen(hwnd, ctypes.byref(pt))
    ctypes.windll.user32.SetCursorPos(pt.x, pt.y)


def hold_s(ms: int):
    """物理键 S（扫描码 0x1F），退后取全景。"""
    ctypes.windll.user32.keybd_event(VK_S, SCAN_S, 0, 0)
    time.sleep(ms / 1000)
    ctypes.windll.user32.keybd_event(VK_S, SCAN_S, 2, 0)


def close(proc):
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()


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

        # 抬头约 28°，让整只桶进入画面；不再后退，避免退出取景范围。
        cap.focus(hwnd)
        cap.move_mouse(0, -160)
        time.sleep(1.2)
        cap.focus(hwnd)
        cap.screenshot(hwnd, REPORTS / "r177_metro_c1_bin_full.png")
        print("SHOT full")

        shutil.copyfile(cap.LOG, REPORTS / "r177_console_final.log")
        print(f"CONSOLE_COPIED={REPORTS / 'r177_console_final.log'}")
        return 0
    finally:
        close(proc)


if __name__ == "__main__":
    raise SystemExit(main())

