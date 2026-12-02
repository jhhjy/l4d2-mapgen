# -*- coding: utf-8 -*-
"""第80轮：迷宫天空盒只有 3 块，先移除它们，验证是不是天空盒顶盖把 func_precipitation 全挡住了。"""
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
WORK = ROOT / "reports" / "compile_test" / "r80_rain_skybox"
BEFORE = ROOT / "maps" / "r80_before"
MAP = "maze_c2"
VMF_PATH = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"


def remove_sky():
    vmf = VMF.parse(VMF_PATH)
    rain = next(ent for ent in vmf.entities if ent["classname"] == "func_precipitation")
    rain["preciptype"] = "0"; rain["renderamt"] = "90"; rain["targetname"] = "rain"
    removed = []
    for solid in list(vmf.brushes):
        mats = [side.mat for side in solid.sides]
        if any("SKYBOX" in m.upper() for m in mats):
            removed.append(solid); vmf.brushes.remove(solid)
    print("removed sky world brushes", len(removed), [str(s.get_bbox()) for s in removed], flush=True)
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
    old = BSP(BEFORE / f"{MAP}.bsp")
    for lump in (BSP_LUMPS.LIGHTING_HDR, BSP_LUMPS.VISIBILITY, BSP_LUMPS.PAKFILE):
        b0.lumps[lump] = old.lumps[lump]
    b0.save(temp_bsp)
    shutil.copy2(temp_bsp, BSP_PATH); shutil.copy2(temp_bsp, GAME / "maps" / f"{MAP}.bsp")
    b1 = BSP(temp_bsp)
    print("bsp", temp_bsp.stat().st_size, "hdr", len(b1.lumps[BSP_LUMPS.LIGHTING_HDR].data), "pvs", len(b1.lumps[BSP_LUMPS.VISIBILITY].data), flush=True)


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
    dst = WORK / f"r80_rain_skybox_{MAP}.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)


def main():
    remove_sky(); compile_full(); screenshot(); print("DONE", flush=True)


if __name__ == "__main__":
    main()
