# -*- coding: utf-8 -*-
"""第80轮：迷宫天空盒顶在 z=480..512，把雨刷顶压到 460，让玩家真正站在雨体积里。"""
from __future__ import annotations

import re
import shutil
import subprocess
import time
from pathlib import Path

from srctools import VMF, Vec
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
GAME_EXE = GAME.parent / "left4dead2.exe"
VBSP = GAME.parent / "bin" / "vbsp.exe"
WORK = ROOT / "reports" / "compile_test" / "r80_rain_low"
BEFORE = ROOT / "maps" / "r80_before"
MAP = "maze_c2"
VMF_PATH = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"
PACK = BEFORE / f"{MAP}.bsp.pakfile"
HDR = BEFORE / f"{MAP}.bsp.hdr"
PVS = BEFORE / f"{MAP}.bsp.pvs"


def edit():
    vmf = VMF.parse(VMF_PATH)
    rain = next(ent for ent in vmf.entities if ent["classname"] == "func_precipitation")
    brush = rain.solids[0]
    for side in brush.sides:
        for p in side.planes:
            if p.z > 0:
                p.z = 460
            elif p.z < 0:
                p.z = 20
    rain["preciptype"] = "6"
    rain["renderamt"] = "150"
    rain["rendercolor"] = "100 135 165"
    rain["minSpeed"] = "25"
    rain["maxSpeed"] = "35"
    print("bbox", [str(Vec(b)) for b in brush.get_bbox()], flush=True)
    VMF_PATH.write_text(vmf.export(inc_version=False), encoding="cp1251")


def compile_full():
    if WORK.exists(): shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    temp_vmf = WORK / f"{MAP}.vmf"; temp_bsp = WORK / f"{MAP}.bsp"
    shutil.copy2(VMF_PATH, temp_vmf)
    p = subprocess.run([str(VBSP), "-game", str(GAME), str(temp_vmf)], cwd=str(VBSP.parent), capture_output=True, text=True)
    (WORK / "vbsp.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
    if p.returncode != 0: raise RuntimeError((p.stdout + p.stderr)[-1000:])
    b0 = BSP(temp_bsp)
    print("full bsp", temp_bsp.stat().st_size, "hdr", len(b0.lumps[BSP_LUMPS.LIGHTING_HDR].data), "pvs", len(b0.lumps[BSP_LUMPS.VISIBILITY].data), flush=True)
    old = BSP(BEFORE / f"{MAP}.bsp")
    for lump in (BSP_LUMPS.LIGHTING_HDR, BSP_LUMPS.VISIBILITY, BSP_LUMPS.PAKFILE):
        b0.lumps[lump] = old.lumps[lump]
    b0.save(temp_bsp)
    shutil.copy2(temp_bsp, BSP_PATH); shutil.copy2(temp_bsp, GAME / "maps" / f"{MAP}.bsp")
    b1 = BSP(temp_bsp)
    print("final bsp", temp_bsp.stat().st_size, "hdr", len(b1.lumps[BSP_LUMPS.LIGHTING_HDR].data), "pvs", len(b1.lumps[BSP_LUMPS.VISIBILITY].data), flush=True)


def screenshot():
    subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
    time.sleep(2)
    subprocess.Popen([str(GAME_EXE), "-game", "left4dead2", "-novid", "-windowed", "-noborder", "-w", "1280", "-h", "720", "-condebug", "+map", MAP], cwd=str(GAME_EXE.parent))
    deadline = time.time() + 35
    while time.time() < deadline:
        p = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process left4dead2 -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowHandle -ne 0} | Select-Object -First 1).Id"], capture_output=True, text=True)
        if p.stdout.strip(): break
        time.sleep(2)
    time.sleep(55)
    p = subprocess.run(["pwsh", "-NoProfile", "-File", str(ROOT / "tool" / "look_up_and_shot.ps1")], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    line = next((x for x in p.stdout.splitlines() if x.startswith("SHOT:")), None)
    if not line: raise RuntimeError((p.stdout + p.stderr)[-800:])
    src = Path(re.match(r"SHOT:\s+(.+?)\s+\d+ B", line).group(1))
    dst = WORK / f"r80_rain_low_{MAP}.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)


def main():
    edit(); compile_full(); screenshot(); print("DONE", flush=True)


if __name__ == "__main__":
    main()
