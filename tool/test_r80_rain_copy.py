# -*- coding: utf-8 -*-
"""第80轮：把 rain_min_test 里已被实拍证明能出雨的 2048 雨体积，原样复制到迷宫出生点。"""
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
WORK = ROOT / "reports" / "compile_test" / "r80_rain_copy"
BEFORE = ROOT / "maps" / "r80_before"
SRC_VMF = ROOT / "maps" / "rain_min_test.vmf"
MAP = "maze_c2"
VMF_PATH = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"


def edit():
    shutil.copy2(BEFORE / f"{MAP}.vmf", VMF_PATH)
    src = VMF.parse(SRC_VMF)
    src_rain = next(e for e in src.entities if e["classname"] == "func_precipitation")
    dst = VMF.parse(VMF_PATH)
    dst_rain = next(e for e in dst.entities if e["classname"] == "func_precipitation")
    old = list(dst_rain.solids)
    new = src_rain.solids[0].copy(vmf_file=dst)
    # 源雨体积中心在 (0,0)，迷宫出生点在 (1920,-200)。
    new.translate(Vec(1920, -200, 0))
    dst_rain.solids.clear(); dst_rain.solids.append(new)
    # 清掉旧 brush，避免两个雨体积同时存在。
    for solid in old:
        if solid in dst.brushes: dst.brushes.remove(solid)
    # 源地图没有天空盒顶盖，这里也先移除迷宫的三块顶盖。
    for solid in list(dst.brushes):
        if any("SKYBOX" in side.mat.upper() for side in solid.sides):
            dst.brushes.remove(solid)
    for key, value in src_rain.items():
        if key != "model": dst_rain[key] = value
    if "density" in dst_rain: del dst_rain["density"]
    print("bbox", [str(Vec(b)) for b in new.get_bbox()], flush=True)
    VMF_PATH.write_text(dst.export(inc_version=False), encoding="cp1251")


def compile_full():
    if WORK.exists(): shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    temp_vmf = WORK / f"{MAP}.vmf"; temp_bsp = WORK / f"{MAP}.bsp"
    shutil.copy2(VMF_PATH, temp_vmf)
    p = subprocess.run([str(VBSP), "-game", str(GAME), str(temp_vmf)], cwd=str(VBSP.parent), capture_output=True, text=True)
    (WORK / "vbsp.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
    if p.returncode != 0: raise RuntimeError((p.stdout + p.stderr)[-1200:])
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
    dst = WORK / f"r80_rain_copy_{MAP}.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)


if __name__ == "__main__":
    edit(); compile_full(); screenshot(); print("DONE", flush=True)
