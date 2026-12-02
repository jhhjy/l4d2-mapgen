# -*- coding: utf-8 -*-
"""R146 诊断：只启动 maze_c3 并检查是否在出生后自动换关到 credits。"""
from __future__ import annotations

import subprocess
import time

import r144_launch_capture as cap

MAP = "maze_c3"
LOG = cap.LOG


def main() -> int:
    """启动、等待，读取 console 关键行，然后结束进程。"""
    if LOG.exists():
        LOG.unlink()
    subprocess.Popen([
        str(cap.EXE), "-novid", "-console", "-condebug", "-windowed", "-w", "1280", "-h", "720",
        "+map", MAP,
    ], cwd=str(cap.GAME_DIR))
    for _ in range(180):
        if LOG.exists() and f"Map: {MAP}" in LOG.read_text(encoding="utf-8", errors="ignore"):
            break
        time.sleep(1)
    else:
        print("NO_MAP_LINE")
        return 2
    time.sleep(18.0)
    text = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    print(f"CONSOLE_BYTES={len(text.encode('utf-8'))}")
    for line in text.splitlines():
        if any(key in line for key in ("Map:", "Host_Changelevel", "MAZE_SPAWN_START", "Engine Error", "credits")):
            print(line)
    print("HAS_CHANGELEVEL", "Host_Changelevel" in text)
    print("HAS_CREDITS", "Map: credits" in text)
    subprocess.run(["taskkill", "/F", "/IM", "left4dead2.exe"], capture_output=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
