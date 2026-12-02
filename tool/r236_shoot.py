# -*- coding: utf-8 -*-
"""R236 实拍：island_c2 环岛海外扩后，从崖边/内圈连拍海平线。

用法：python tool\r236_shoot.py
"""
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
CAMERAS = [
    ("edge", "-4100.00 -4100.00 250.00", "315 0 0"),
    ("edge_high", "-4300.00 -4300.00 300.00", "315 0 0"),
    ("land", "-3500.00 -3500.00 300.00", "315 0 0"),
]


def main() -> int:
    """启动、审计 console、按键控并连拍。"""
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
    # 32MB BSP 可能比之前慢，等待更久再读 console。
    time.sleep(24.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    bad = [x for x in cap.console_errors(text) if x != "missing stringtable dictionary"]
    print(f"CONSOLE_BYTES={cap.LOG.stat().st_size if cap.LOG.exists() else 0} BAD={bad}")
    if bad:
        print("CONSOLE_ERROR_ABORT")
        return 4

    def cmd(text_cmd: str) -> None:
        """输入一条控制台命令。"""
        ss.type_text(text_cmd)
        ss.tap(ss.VK_RETURN, 0x1C)
        time.sleep(0.45)

    cap.focus(hwnd)
    ss.tap(ss.VK_OEM_3, 0x29)
    time.sleep(0.8)
    for c in ("sv_cheats 1", "god 1", "director_stop", "ent_remove_all infected",
              "ent_remove_all witch", "sv_infinite_ammo 1"):
        cmd(c)
    ss.tap(ss.VK_OEM_3, 0x29)
    time.sleep(2.0)

    for cam, pos, ang in CAMERAS:
        cap.focus(hwnd)
        ss.tap(ss.VK_OEM_3, 0x29)
        time.sleep(0.6)
        for c in (f"setpos {pos}", f"setang {ang}", "ent_remove_all infected"):
            cmd(c)
        ss.tap(ss.VK_OEM_3, 0x29)
        time.sleep(1.6)
        for i in range(2):
            path = ROOT / "reports" / f"r236_c2_seax_{cam}_{i}.png"
            screenshot(hwnd, path)
            print("SHOT", cam, i)
            time.sleep(1.6)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
