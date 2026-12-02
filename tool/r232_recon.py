# -*- coding: utf-8 -*-
"""R232 只读勘察：进 island_c2，先读 console，再切两个海岸机位抓图。"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
import r144_launch_capture as cap  # noqa: E402
import r133_setscene as ss  # noqa: E402
from r126_capture import screenshot  # noqa: E402

MAP = "island_c2"
cap.MAP = MAP
OUT1 = ROOT / "reports" / "r232_recon_sand_west.png"
OUT2 = ROOT / "reports" / "r232_recon_sand_north.png"


def main() -> int:
    """启动、审计 console、切机位抓图。"""
    if cap.LOG.exists():
        cap.LOG.unlink()
    if not cap.find_window():
        subprocess.Popen([
            str(cap.EXE), "-novid", "-console", "-condebug", "-windowed", "-w", "1280", "-h", "720",
            "+map", MAP,
        ], cwd=str(cap.GAME_DIR))
    hwnd = 0
    for _ in range(90):
        hwnd = cap.find_window()
        if hwnd:
            break
        time.sleep(0.6)
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    time.sleep(2.0)
    cap.focus(hwnd)
    if not cap.wait_map():
        print("MAP_LINE_WAIT_FAIL")
        return 3
    time.sleep(20.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    bad = cap.console_errors(text)
    print(f"CONSOLE_BYTES={cap.LOG.stat().st_size if cap.LOG.exists() else 0} BAD={bad}")
    if bad:
        print("CONSOLE_ERROR_ABORT")
        return 4

    cap.focus(hwnd)
    time.sleep(0.3)
    ss.tap(ss.VK_OEM_3, 0x29)
    time.sleep(0.8)
    for cmd in ("sv_cheats 1", "cl_showpos 1", "setpos -2050.00 -1650.00 1345.00", "setang -8 -140 0"):
        ss.type_text(cmd)
        ss.tap(ss.VK_RETURN, 0x1C)
        time.sleep(0.45)
    ss.tap(ss.VK_OEM_3, 0x29)
    time.sleep(1.6)
    print("SHOT1", screenshot(hwnd, OUT1))

    cap.focus(hwnd)
    ss.tap(ss.VK_OEM_3, 0x29)
    time.sleep(0.7)
    for cmd in ("setpos -2300.00 -1650.00 1348.00", "setang -6 -90 0"):
        ss.type_text(cmd)
        ss.tap(ss.VK_RETURN, 0x1C)
        time.sleep(0.45)
    ss.tap(ss.VK_OEM_3, 0x29)
    time.sleep(1.6)
    print("SHOT2", screenshot(hwnd, OUT2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
