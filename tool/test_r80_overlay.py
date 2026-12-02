# -*- coding: utf-8 -*-
"""第80轮：改用 rain_min_test 已验证的 env_screenoverlay 雨幕，确认屏幕空间雨在迷宫可见。"""
from __future__ import annotations

import re
import shutil
import subprocess
import time
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS
from srctools.vmf import Output

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
GAME_EXE = GAME.parent / "left4dead2.exe"
VBSP = GAME.parent / "bin" / "vbsp.exe"
WORK = ROOT / "reports" / "compile_test" / "r80_overlay"
BEFORE = ROOT / "maps" / "r80_before"
MAP = "maze_c2"
VMF_PATH = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"


def edit():
    vmf = VMF.parse(VMF_PATH)
    overlay = next((e for e in vmf.entities if e["classname"] == "env_screenoverlay" and e["targetname"] == "rain_screen"), None)
    if overlay is None:
        overlay = vmf.create_ent("env_screenoverlay", targetname="rain_screen", origin="0 0 0",
                                 OverlayName1="coord2map/rain_overlay", OverlayTime1="3600",
                                 OverlayName2="coord2map/rain_overlay", OverlayTime2="3600")
    auto = next((e for e in vmf.entities if e["classname"] == "logic_auto"), None)
    if auto is None:
        auto = vmf.create_ent("logic_auto", origin="0 0 0")
    if not any(o.target == "rain_screen" and o.input == "StartOverlays" for o in auto.outputs):
        auto.outputs.append(Output("OnMapSpawn", "rain_screen", "StartOverlays", ""))
    VMF_PATH.write_text(vmf.export(inc_version=False), encoding="cp1251")
    print("overlay added", flush=True)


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
    time.sleep(50)
    p = subprocess.run(["pwsh", "-NoProfile", "-File", str(ROOT / "tool" / "look_up_more_and_shot.ps1")], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    line = next((x for x in p.stdout.splitlines() if x.startswith("SHOT:")), None)
    if not line: raise RuntimeError((p.stdout + p.stderr)[-800:])
    src = Path(re.match(r"SHOT:\s+(.+?)\s+\d+ B", line).group(1))
    dst = WORK / f"r80_overlay_{MAP}.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)


if __name__ == "__main__":
    edit(); compile_full(); screenshot(); print("DONE", flush=True)
