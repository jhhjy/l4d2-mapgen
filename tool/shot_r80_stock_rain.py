# -*- coding: utf-8 -*-
"""第80轮：官方 c4m2 安全屋起飞，noclip 向前穿出室内，确认官方雨是否真的能渲染。"""
from __future__ import annotations

import re
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
GAME_EXE = GAME.parent / "left4dead2.exe"
WORK = ROOT / "reports" / "compile_test" / "r80_stock_rain"
MAP = "c4m2_sugarmill_a"


def screenshot():
    if WORK.exists(): shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
    time.sleep(2)
    subprocess.Popen([str(GAME_EXE), "-game", "left4dead2", "-novid", "-windowed", "-noborder", "-w", "1280", "-h", "720", "-condebug",
                      "+map", MAP, "+sv_cheats", "1", "+noclip", "+forward"], cwd=str(GAME_EXE.parent))
    deadline = time.time() + 35
    while time.time() < deadline:
        p = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process left4dead2 -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowHandle -ne 0} | Select-Object -First 1).Id"], capture_output=True, text=True)
        if p.stdout.strip(): break
        time.sleep(2)
    time.sleep(30)
    p = subprocess.run(["pwsh", "-NoProfile", "-File", str(ROOT / "tool" / "look_up_and_shot.ps1")], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    line = next((x for x in p.stdout.splitlines() if x.startswith("SHOT:")), None)
    if not line: raise RuntimeError((p.stdout + p.stderr)[-800:])
    src = Path(re.match(r"SHOT:\s+(.+?)\s+\d+ B", line).group(1))
    dst = WORK / f"r80_stock_rain_{MAP}.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)


if __name__ == "__main__":
    screenshot(); print("DONE", flush=True)
