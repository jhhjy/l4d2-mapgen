# -*- coding: utf-8 -*-
"""第80轮：把最小雨图的 func 和屏雨拆开，判断哪一个才是实拍里看到的雨。
两个变体都用 -onlyents，保留原 BSP 的 HDR/PVS，避免地图因为缺光照被退回主菜单。
"""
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
WORK = ROOT / "reports" / "compile_test" / "r80_rain_split"
SRC_VMF = ROOT / "maps" / "rain_min_test.vmf"
SRC_BSP = GAME / "maps" / "rain_min_test.bsp"
MAPS = [("rain_min_func_only", "func"), ("rain_min_overlay_only", "overlay")]


def make_variant(name: str, keep: str):
    d = WORK / name
    if d.exists(): shutil.rmtree(d)
    d.mkdir(parents=True)
    vmf = VMF.parse(SRC_VMF)
    for ent in list(vmf.entities):
        if keep == "func" and ent["classname"] == "env_screenoverlay":
            vmf.entities.remove(ent)
        if keep == "func" and ent["classname"] == "logic_auto":
            ent.outputs = [o for o in ent.outputs if "rain_screen" not in str(o)]
        if keep == "overlay" and ent["classname"] == "func_precipitation":
            vmf.entities.remove(ent)
    out_vmf = d / f"{name}.vmf"
    out_vmf.write_text(vmf.export(inc_version=False), encoding="cp1251")
    # 必须完整 vbsp：-onlyents 产物会被游戏判定为 “not final!!”，直接退回主菜单
    p = subprocess.run([str(VBSP), "-game", str(GAME), str(out_vmf)], cwd=str(VBSP.parent), capture_output=True, text=True)
    (d / "vbsp.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
    if p.returncode != 0: raise RuntimeError((p.stdout + p.stderr)[-1200:])
    built = d / f"{name}.bsp"
    # 完整 vbsp 会丢掉 PAKFILE（其中是 stringtable_dictionary.dct 和 cubemap），从原图回填。
    src = BSP(SRC_BSP)
    b = BSP(built)
    b.lumps[BSP_LUMPS.PAKFILE].data = src.lumps[BSP_LUMPS.PAKFILE].data
    b.save(built)
    shutil.copy2(built, GAME / "maps" / f"{name}.bsp")
    b = BSP(built)
    print(name, "bsp", built.stat().st_size, "hdr", len(b.lumps[BSP_LUMPS.LIGHTING_HDR].data), "pvs", len(b.lumps[BSP_LUMPS.VISIBILITY].data), "pak", len(b.lumps[BSP_LUMPS.PAKFILE].data), flush=True)
    return d


def shot(name: str, d: Path):
    subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
    time.sleep(2)
    subprocess.Popen([str(GAME_EXE), "-game", "left4dead2", "-novid", "-windowed", "-noborder", "-w", "1280", "-h", "720", "-map", name], cwd=str(GAME_EXE.parent))
    time.sleep(25)
    subprocess.run(["powershell", "-NoProfile", "-Command", "$ws=New-Object -ComObject WScript.Shell; $ws.AppActivate('Left 4 Dead 2')|Out-Null; Start-Sleep -Milliseconds 800; $ws.SendKeys('{ENTER}')"], capture_output=True, text=True)
    time.sleep(40)
    p = subprocess.run(["pwsh", "-NoProfile", "-File", str(ROOT / "tool" / "look_up_more_and_shot.ps1")], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    line = next((x for x in p.stdout.splitlines() if x.startswith("SHOT:")), None)
    if not line: raise RuntimeError((p.stdout + p.stderr)[-800:])
    src = Path(re.match(r"SHOT:\s+(.+?)\s+\d+ B", line).group(1))
    dst = d / f"{name}.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)


if __name__ == "__main__":
    for name, keep in MAPS:
        d = make_variant(name, keep)
        shot(name, d)
    print("DONE", flush=True)
