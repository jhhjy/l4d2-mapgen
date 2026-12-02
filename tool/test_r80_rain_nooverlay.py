# -*- coding: utf-8 -*-
"""第80轮：去 rain_min_test 的屏雨 overlay，单测 func_precipitation 是否真能出雨。"""
from __future__ import annotations

import re
import shutil
import subprocess
import time
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
GAME_EXE = GAME.parent / "left4dead2.exe"
VBSP = GAME.parent / "bin" / "vbsp.exe"
WORK = ROOT / "reports" / "compile_test" / "r80_rain_nooverlay"
SRC = ROOT / "maps" / "rain_min_test.vmf"
MAP = "rain_min_nooverlay"


def build():
    if WORK.exists(): shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    vmf = VMF.parse(SRC)
    for ent in list(vmf.entities):
        if ent["classname"] == "env_screenoverlay": vmf.entities.remove(ent)
        elif ent["classname"] == "ambient_generic": vmf.entities.remove(ent)
        elif ent["classname"] == "logic_auto":
            ent.outputs.clear()
    out_vmf = WORK / f"{MAP}.vmf"
    out_vmf.write_text(vmf.export(inc_version=False), encoding="cp1251")
    p = subprocess.run([str(VBSP), "-game", str(GAME), str(out_vmf)], cwd=str(VBSP.parent), capture_output=True, text=True)
    (WORK / "vbsp.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
    if p.returncode != 0: raise RuntimeError((p.stdout + p.stderr)[-1200:])
    shutil.copy2(WORK / f"{MAP}.bsp", GAME / "maps" / f"{MAP}.bsp")
    b = BSP(WORK / f"{MAP}.bsp")
    print("bsp", (WORK / f"{MAP}.bsp").stat().st_size, "hdr", len(b.lumps[BSP_LUMPS.LIGHTING_HDR].data), "pvs", len(b.lumps[BSP_LUMPS.VISIBILITY].data), flush=True)


def screenshot():
    subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
    time.sleep(2)
    subprocess.Popen([str(GAME_EXE), "-game", "left4dead2", "-novid", "-windowed", "-noborder", "-w", "1280", "-h", "720", "-map", MAP], cwd=str(GAME_EXE.parent))
    time.sleep(50)
    p = subprocess.run(["pwsh", "-NoProfile", "-File", str(ROOT / "tool" / "look_up_more_and_shot.ps1")], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    line = next((x for x in p.stdout.splitlines() if x.startswith("SHOT:")), None)
    if not line: raise RuntimeError((p.stdout + p.stderr)[-800:])
    src = Path(re.match(r"SHOT:\s+(.+?)\s+\d+ B", line).group(1))
    dst = WORK / f"r80_rain_nooverlay_{MAP}.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)


if __name__ == "__main__":
    build(); screenshot(); print("DONE", flush=True)
