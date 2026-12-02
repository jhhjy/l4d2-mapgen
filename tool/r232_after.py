# -*- coding: utf-8 -*-
"""R232：启动 island_c2，读 console 无错后在同机位抓改动后实拍。"""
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
SHOTS = [
    ("r232_island_c2_tire_after.png", "-2200.00 -1980.00 1226.00", "-18 124 0"),
    ("r232_island_c2_tire_after_b.png", "-2100.00 -2150.00 1226.00", "-7 122 0"),
    ("r232_island_c2_tire_after_close.png", "-2200.00 -1900.00 1226.00", "-25 152 0"),
]


def main() -> int:
    """启动、审计 console、逐机位抓图。"""
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
    if cap.LOG.exists():
        cap.LOG.unlink()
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
    time.sleep(22.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    bad = cap.console_errors(text)
    print(f"CONSOLE_BYTES={cap.LOG.stat().st_size if cap.LOG.exists() else 0} BAD={bad} MAP={'Map: island_c2' in text}")
    if bad:
        print("CONSOLE_ERROR_ABORT")
        return 4

    def shot(name: str, pos: str, ang: str) -> None:
        """切机位并抓图。"""
        cap.focus(hwnd)
        ss.tap(ss.VK_OEM_3, 0x29)
        time.sleep(0.7)
        for cmd in ("sv_cheats 1", f"setpos {pos}", f"setang {ang}"):
            ss.type_text(cmd)
            ss.tap(ss.VK_RETURN, 0x1C)
            time.sleep(0.45)
        ss.tap(ss.VK_OEM_3, 0x29)
        time.sleep(1.6)
        print(name, screenshot(hwnd, ROOT / "reports" / name))

    for item in SHOTS:
        shot(*item)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
