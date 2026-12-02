# -*- coding: utf-8 -*-
"""R230 A/B：启动 metro_c1，固定北侧回看机位，抓天花灯位。

用法：python r230_ab_context.py <输出png>
只启动一个实例；先读 console 无错误再键控。
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r133_setscene as ss  # noqa: E402
import r144_launch_capture as rc  # noqa: E402
from r126_capture import screenshot  # noqa: E402

GAME_DIR = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
EXE = GAME_DIR / "left4dead2.exe"
LOG = GAME_DIR / "left4dead2" / "console.log"
OUT = Path(sys.argv[1])


def main() -> int:
    """启动、审计、切机位、抓图。"""
    if LOG.exists():
        LOG.unlink()
    if not rc.find_window():
        subprocess.Popen([
            str(EXE), "-novid", "-console", "-condebug", "-windowed", "-w", "1280", "-h", "720",
            "-nocef", "+map", "metro_c1",
        ], cwd=str(GAME_DIR))
    hwnd = 0
    for _ in range(90):
        hwnd = rc.find_window()
        if hwnd:
            break
        time.sleep(0.6)
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    time.sleep(45.0)
    text = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad = [p for p in ("Host_Error", "Engine Error", "CMapLoaderHelper", "missing stringtable dictionary",
                       "MapEntity_ParseAllEntities", "found entity when expecting") if p in text]
    print(f"CONSOLE_BYTES={LOG.stat().st_size if LOG.exists() else 0} MAP={'Map: metro_c1' in text} BAD={bad}")
    if bad:
        return 4
    ss.focus(hwnd)
    time.sleep(0.3)
    ss.tap(ss.VK_OEM_3, 0x29)
    time.sleep(0.8)
    for cmd in ("sv_cheats 1", "setpos -2444.37 4150.00 -700.00", "setang -44 270 0"):
        ss.type_text(cmd)
        ss.tap(ss.VK_RETURN, 0x1C)
        time.sleep(0.5)
    ss.tap(ss.VK_OEM_3, 0x29)
    time.sleep(1.4)
    size = screenshot(hwnd, OUT)
    print(f"SAVED {OUT} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
