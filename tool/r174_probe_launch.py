# -*- coding: utf-8 -*-
"""R174：metro_c3 行李箱默认机位干净实拍（不带 showpos）。

先确认游戏进程关闭，再启动、等 18 秒、检查 console，最后保存 1280×720。
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "r174_metro_c3_luggage_default.png"
BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
)


def close_game(proc: subprocess.Popen) -> None:
    """温和关闭，超时强杀。"""
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()


def main() -> int:
    """启动并抓干净默认机位。"""
    cap.MAP = "metro_c3"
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
         "-w", "1280", "-h", "720", "+map", "metro_c3"],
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
