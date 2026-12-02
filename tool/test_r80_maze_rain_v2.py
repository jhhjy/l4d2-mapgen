# -*- coding: utf-8 -*-
"""第80轮：迷宫四层分层雨幕测试（远雨×2 + 近雨×2），原点抬到 1200 避开地面 leaf。"""
from __future__ import annotations

import re
import shutil
import subprocess
import time
from pathlib import Path

from srctools import VMF
from srctools.vmf import Output
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
GAME_EXE = GAME.parent / "left4dead2.exe"
VBSP = GAME.parent / "bin" / "vbsp.exe"
WORK = ROOT / "reports" / "compile_test" / "r80_maze_rain_v2"
MAP = "maze_c2_rain_v2"
SRC_VMF = ROOT / "maps" / "r80_before" / "maze_c2.vmf"
SRC_BSP = ROOT / "maps" / "r80_before" / "maze_c2.bsp"


def build():
    if WORK.exists(): shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    vmf = VMF.parse(SRC_VMF)
    for ent in list(vmf.entities):
        if ent["classname"] in ("func_precipitation", "env_screenoverlay", "ambient_generic"):
            vmf.entities.remove(ent)
    spawn = next(ent["origin"] for ent in vmf.entities if ent["classname"] == "info_player_start")
    # 原点抬到 1200：z32 在迷宫地面 leaf，客户端收不到这个点实体，屏雨就不会启动
    vmf.create_ent(
        "env_screenoverlay",
        targetname="rain_screen",
        OverlayName1="coord2map/rain_far_1",
        OverlayName2="coord2map/rain_far_2",
        OverlayName3="coord2map/rain_near_1",
        OverlayName4="coord2map/rain_near_2",
        OverlayTime1="3600", OverlayTime2="3600", OverlayTime3="3600", OverlayTime4="3600",
        origin="1920 -200 1200",
    )
    auto = vmf.create_ent("logic_auto")
    auto.outputs.append(Output("OnMapSpawn", "rain_screen", "StartOverlays", "", 0.0))
    out_vmf = WORK / f"{MAP}.vmf"
    out_vmf.write_text(vmf.export(inc_version=False), encoding="cp1251")
    p = subprocess.run([str(VBSP), "-game", str(GAME), str(out_vmf)], cwd=str(VBSP.parent), capture_output=True, text=True)
    (WORK / "vbsp.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
    if p.returncode != 0: raise RuntimeError((p.stdout + p.stderr)[-1200:])
    built = WORK / f"{MAP}.bsp"
    src = BSP(SRC_BSP)
    b = BSP(built)
    for lump_name in ("LIGHTING", "LIGHTING_HDR", "VISIBILITY", "PAKFILE"):
        lump = getattr(BSP_LUMPS, lump_name)
        b.lumps[lump].data = src.lumps[lump].data
    b.save(built)
    shutil.copy2(built, GAME / "maps" / f"{MAP}.bsp")
    print("bsp", built.stat().st_size, "hdr", len(b.lumps[BSP_LUMPS.LIGHTING_HDR].data), "pvs", len(b.lumps[BSP_LUMPS.VISIBILITY].data), "spawn", spawn, flush=True)


def shot():
    subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
    time.sleep(2)
    subprocess.Popen([str(GAME_EXE), "-game", "left4dead2", "-novid", "-windowed", "-noborder", "-w", "1280", "-h", "720", "+map", MAP], cwd=str(GAME_EXE.parent))
    time.sleep(50)
    p = subprocess.run(["pwsh", "-NoProfile", "-File", str(ROOT / "tool" / "look_up_more_and_shot.ps1")], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    line = next((x for x in p.stdout.splitlines() if x.startswith("SHOT:")), None)
    if not line: raise RuntimeError((p.stdout + p.stderr)[-800:])
    src = Path(re.match(r"SHOT:\s+(.+?)\s+\d+ B", line).group(1))
    dst = WORK / f"r80_maze_rain_v2_{MAP}.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)


if __name__ == "__main__":
    build(); shot(); print("DONE", flush=True)
