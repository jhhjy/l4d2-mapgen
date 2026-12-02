# -*- coding: utf-8 -*-
"""第80轮：清空 PVS，排除旧 PVS 与新 brush 几何不匹配导致雨实体被剔除。"""
from __future__ import annotations

import re
import shutil
from pathlib import Path
import subprocess
import time

from srctools.bsp import BSP, BSP_LUMPS, Lump

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
GAME_EXE = GAME.parent / "left4dead2.exe"
WORK = ROOT / "reports" / "compile_test" / "r80_no_pvs"
MAP = "maze_c2"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"


def clear_pvs():
    b = BSP(BSP_PATH)
    b.lumps[BSP_LUMPS.VISIBILITY] = Lump(BSP_LUMPS.VISIBILITY, version=b.lumps[BSP_LUMPS.VISIBILITY].version, data=b"")
    b.save(BSP_PATH)
    shutil.copy2(BSP_PATH, GAME / "maps" / f"{MAP}.bsp")
    print("pvs cleared", len(BSP(BSP_PATH).lumps[BSP_LUMPS.VISIBILITY].data), flush=True)


def screenshot():
    subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
    time.sleep(2)
    subprocess.Popen([str(GAME_EXE), "-game", "left4dead2", "-novid", "-windowed", "-noborder", "-w", "1280", "-h", "720", "-condebug", "+map", MAP], cwd=str(GAME_EXE.parent))
    deadline = time.time() + 35
    while time.time() < deadline:
        p = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process left4dead2 -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowHandle -ne 0} | Select-Object -First 1).Id"], capture_output=True, text=True)
        if p.stdout.strip(): break
        time.sleep(2)
    time.sleep(50)
    p = subprocess.run(["pwsh", "-NoProfile", "-File", str(ROOT / "tool" / "look_up_more_and_shot.ps1")], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    line = next((x for x in p.stdout.splitlines() if x.startswith("SHOT:")), None)
    if not line: raise RuntimeError((p.stdout + p.stderr)[-800:])
    src = Path(re.match(r"SHOT:\s+(.+?)\s+\d+ B", line).group(1))
    WORK.mkdir(parents=True, exist_ok=True)
    dst = WORK / f"r80_no_pvs_{MAP}.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)


if __name__ == "__main__":
    clear_pvs(); screenshot(); print("DONE", flush=True)
