# -*- coding: utf-8 -*-
"""R171：单次启动 skyscraper_c1，先审计 console，再抓默认机位。

不键控、不切菜单；只启动一个实例并保留。STEAMAUTH / Engine Error / 材质或模型
加载错误都会阻止截图。
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap

MAP = "skyscraper_c1"
OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r171_skyscraper_c1_hydrant_default.png")
BAD_PATTERNS = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
)


def console_bad(text: str) -> list[str]:
    """返回阻止截图验收的 console 错误。"""
    return [p for p in BAD_PATTERNS if p in text]


def main() -> int:
    """单次启动、读 console、抓默认机位。"""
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
        [str(cap.EXE), "-novid", "-console", "-condebug", "-windowed",
         "-w", "1280", "-h", "720", "+map", MAP],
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
        if not keep_game and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
