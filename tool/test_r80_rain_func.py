# -*- coding: utf-8 -*-
"""第80轮：迷宫 c2 现有 func_precipitation 体积扩到玩家高度，完整编译试雨。"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import time
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS
from srctools.math import Vec
from srctools.vmf import Side, Solid

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
GAME_EXE = GAME.parent / "left4dead2.exe"
VBSP = GAME.parent / "bin" / "vbsp.exe"
CAPTURE = ROOT / "tool" / "capture-game.ps1"
WORK = ROOT / "reports" / "compile_test" / "r80_rain_func"
MAP = "maze_c2"
VMF_PATH = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
BSP_PATH = ROOT / "maps" / f"{MAP}.bsp"
BACKUP = ROOT / "maps" / "r80_before"


def add_rain_brush():
    shutil.copy2(BACKUP / f"{MAP}.vmf", VMF_PATH)
    shutil.copy2(BACKUP / f"{MAP}.bsp", BSP_PATH)
    vmf = VMF.parse(VMF_PATH)
    rain = next(ent for ent in vmf.entities if ent["classname"] == "func_precipitation")
    rain["preciptype"] = "6"       # Particle Rain Storm（L4D2 的 Hard Rain / The Passing 用的就是它）
    rain["density"] = "80"
    rain["renderamt"] = "150"
    rain["rendercolor"] = "100 135 165"
    # 原体积 z 420-440，玩家 z≈32，雨只在头顶以上的薄层里，出生区看不到。
    # 保留原 Hammer 生成的 brush 面结构，只把 420 的点下移到 -200、440 的点上移到 700。
    for solid in rain.solids:
        for side in solid.sides:
            for point in side.planes:
                if abs(point.z - 420) < 0.01:
                    point.z = -200
                elif abs(point.z - 440) < 0.01:
                    point.z = 1200
    VMF_PATH.write_text(vmf.export(inc_version=False), encoding="cp1251")
    print("rain brush z -200..700", flush=True)


def compile_full():
    if WORK.exists(): shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    temp_vmf = WORK / f"{MAP}.vmf"; temp_bsp = WORK / f"{MAP}.bsp"
    shutil.copy2(VMF_PATH, temp_vmf)
    p = subprocess.run([str(VBSP), "-game", str(GAME), str(temp_vmf)], cwd=str(VBSP.parent), capture_output=True, text=True)
    (WORK / "vbsp_full.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
    if p.returncode != 0 or not temp_bsp.exists():
        raise RuntimeError((p.stdout + p.stderr)[-1200:])
    print("full bsp", temp_bsp.stat().st_size, flush=True)
    old = BSP(BACKUP / f"{MAP}.bsp")
    new = BSP(temp_bsp)
    print("hdr/pvs before", len(new.lumps[BSP_LUMPS.LIGHTING_HDR].data), len(new.lumps[BSP_LUMPS.VISIBILITY].data), flush=True)
    new.lumps[BSP_LUMPS.LIGHTING_HDR].data = old.lumps[BSP_LUMPS.LIGHTING_HDR].data
    new.lumps[BSP_LUMPS.VISIBILITY].data = old.lumps[BSP_LUMPS.VISIBILITY].data
    new.lumps[BSP_LUMPS.PAKFILE].data = old.lumps[BSP_LUMPS.PAKFILE].data
    new.save()
    print("hdr/pvs after", len(BSP(temp_bsp).lumps[BSP_LUMPS.LIGHTING_HDR].data), len(BSP(temp_bsp).lumps[BSP_LUMPS.VISIBILITY].data), flush=True)
    shutil.copy2(temp_bsp, BSP_PATH)
    shutil.copy2(temp_bsp, GAME / "maps" / f"{MAP}.bsp")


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
    dst = WORK / f"r80_rain_func_{MAP}.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)
    return str(dst)


def main():
    add_rain_brush(); compile_full(); shot = screenshot()
    (WORK / "r80_rain_func.json").write_text(json.dumps({"map": MAP, "shot": shot}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
