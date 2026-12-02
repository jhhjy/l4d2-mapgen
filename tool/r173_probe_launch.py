# -*- coding: utf-8 -*-
"""R173：候选地图默认机位只读抓图。

用法：python tool/r173_probe_launch.py metro_c3
每次只启动一张图，先检查 console 是否干净，再保存 1280×720 默认机位；
抓图后关闭游戏，方便下一张候选。
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT_DIR = ROOT / "reports"
BAD_PATTERNS = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
)


def console_bad(text: str) -> list[str]:
    """返回阻止截图验收的 console 错误。"""
    return [p for p in BAD_PATTERNS if p in text]


def close_game(proc: subprocess.Popen) -> None:
    """尽量温和关闭游戏，超时再强杀。"""
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()


def main(map_name: str) -> int:
    """单次启动、审计 console、抓默认机位并关闭。"""
    cap.MAP = map_name
    out = OUT_DIR / f"r173_{map_name}_default.png"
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
         "-w", "1280", "-h", "720", "+map", map_name],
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
        bad = console_bad(text)
        size = cap.LOG.stat().st_size if cap.LOG.exists() else 0
        print(f"CONSOLE_BYTES={size} BAD={bad}")
        if bad:
            print("CONSOLE_ERROR_ABORT")
            return 6

        cap.focus(hwnd)
        width, height = cap.screenshot(hwnd, out)
        print(f"SAVED {out} {width}x{height}")
        return 0
    finally:
        close_game(proc)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("用法：python tool/r173_probe_launch.py <map>")
    raise SystemExit(main(sys.argv[1]))

