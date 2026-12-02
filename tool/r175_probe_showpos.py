# -*- coding: utf-8 -*-
"""R175：island_c3 默认机位带 cl_showpos 只读抓图。

先确认 console 无报错再启动；图只用于读相机坐标/角度，不改地图。
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "r175_island_c3_showpos.png"
BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
)


def close_game(proc: subprocess.Popen) -> None:
    """温和关闭；超时强杀。"""
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()


def main() -> int:
    """启动、等待载入、抓图、关闭。"""
    for _ in range(20):
        if not cap.find_window():
            break
        time.sleep(0.5)
    else:
        print("EXISTING_GAME_WINDOW")
        return 2
    cap.MAP = "island_c3"
    if cap.LOG.exists():
        cap.LOG.unlink()
    proc = subprocess.Popen(
        [str(cap.EXE), "-novid", "-console", "-condebug", "-windowed",
         "-w", "1280", "-h", "720", "+cl_showpos", "1", "+map", "island_c3"],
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
            return 4
        cap.focus(hwnd)
        if not cap.wait_map():
            print("MAP_LINE_WAIT_FAIL")
            return 5
        time.sleep(18.0)
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        bad = [p for p in BAD if p in text]
        print(f"CONSOLE_BYTES={cap.LOG.stat().st_size if cap.LOG.exists() else 0} BAD={bad}")
        if bad:
            return 6
        cap.focus(hwnd)
        width, height = cap.screenshot(hwnd, OUT)
        print(f"SAVED {OUT} {width}x{height}")
        return 0
    finally:
        close_game(proc)


if __name__ == "__main__":
    raise SystemExit(main())

