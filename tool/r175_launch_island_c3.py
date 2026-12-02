# -*- coding: utf-8 -*-
"""R175：单次启动 island_c3，先审计 console，再抓默认机位。

本脚本不切换菜单、不键控；只启动一个游戏实例并保留给本轮后续操作。
任何 STEAMAUTH / No Steam logon / Engine Error / 模型加载错误都阻止截图。
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap

MAP = "island_c3"
OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r175_island_c3_beachchair_default.png")
BAD_PATTERNS = (
    "STEAMAUTH",
    "No Steam logon",
    "Disconnect:",
    "Error reading material",
    "Material not found",
    "not precached",
    "CModelLoader",
    "MapEntity",
    "Engine Error",
    "Leak",
    "classname missing",
    "Unable to load",
    "Failed to load",
)


def console_bad(text: str) -> list[str]:
    """返回会阻止截图验收的 console 错误。"""
    return [p for p in BAD_PATTERNS if p in text]


def main() -> int:
    """单次启动、审计 console、抓默认机位。"""
    cap.MAP = MAP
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
        [
            str(cap.EXE), "-novid", "-console", "-condebug", "-windowed",
            "-w", "1280", "-h", "720", "+map", MAP,
        ],
        cwd=str(cap.GAME_DIR),
    )
    keep_game = False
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

        # Map 行早于真正载入结束；场景稳定后再读 console，确认无错误才截图。
        time.sleep(18.0)
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        bad = console_bad(text)
        size = cap.LOG.stat().st_size if cap.LOG.exists() else 0
        print(f"CONSOLE_BYTES={size} BAD={bad}")
        if bad:
            print("CONSOLE_ERROR_ABORT")
            return 6

        cap.focus(hwnd)
        size = cap.screenshot(hwnd, OUT)
        print(f"SAVED {OUT} {size[0]}x{size[1]}")
        keep_game = True
        return 0
    finally:
        # 成功时保留本实例供同轮键控；失败时只终止本次启动的进程。
        if not keep_game and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())




