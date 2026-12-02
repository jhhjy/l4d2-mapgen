# -*- coding: utf-8 -*-
"""R240：只验证游戏控制台键控通道是否生效；不改地图、不写最终证据。"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap
import r239_console

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")


def main() -> int:
    """启动地图，发送 echo/getpos，读回 console 确认命令是否到达。"""
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2)
    if cap.LOG.exists():
        cap.LOG.unlink()
    subprocess.Popen([
        str(cap.EXE), "-novid", "-console", "-condebug", "-windowed", "-w", "1280", "-h", "720",
        "+map", "wheat_c2",
    ], cwd=str(cap.GAME_DIR))
    hwnd = 0
    for _ in range(100):
        hwnd = cap.find_window()
        if hwnd:
            break
        time.sleep(0.6)
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    time.sleep(2)
    print("FOCUS", cap.focus(hwnd))
    print("WAIT_MAP", cap.wait_map())
    time.sleep(8)
    r239_console.send([
        "echo R240_CONSOLE_PROBE",
        "sv_cheats 1",
        "getpos",
        "echo R240_CHEATS_PROBE",
    ])
    time.sleep(1)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    print("ECHO_1", text.count("R240_CONSOLE_PROBE"))
    print("ECHO_2", text.count("R240_CHEATS_PROBE"))
    print("GETPOS", text.count("setpos"))
    print("TAIL")
    print("\n".join(text.splitlines()[-20:]))
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
