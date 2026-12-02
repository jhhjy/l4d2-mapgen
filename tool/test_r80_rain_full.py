# -*- coding: utf-8 -*-
"""第80轮：完整 vbsp 后测试雨粒子，判断 onlyents/stringtable 是否是原因。"""
from __future__ import annotations

import json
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
CAPTURE = ROOT / "tool" / "capture-game.ps1"
WORK = ROOT / "reports" / "compile_test" / "r80_rain_full"
MAP = "wheat_c2"
VMF_PATH = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"
BACKUP = ROOT / "maps" / "r80_before"


def add_particles():
    shutil.copy2(BACKUP / f"{MAP}.vmf", VMF_PATH)
    shutil.copy2(BACKUP / f"{MAP}.bsp", BSP_PATH)
    vmf = VMF.parse(VMF_PATH)
    spawn = next((ent["origin"] for ent in vmf.entities if ent["classname"] == "info_player_start"), "0 0 0")
    xyz = [float(x) for x in spawn.split()]
    high = f"{xyz[0]:.2f} {xyz[1]:.2f} {xyz[2] + 350:.2f}"
    for ent in list(vmf.entities):
        if ent["classname"] in ("info_particle_system", "info_target"):
            vmf.entities.remove(ent)
    vmf.create_ent("info_target", targetname="rain_cp1", origin=high)
    for effect in ("rain_sheet", "rain"):
        ent = vmf.create_ent("info_particle_system", origin=high, angles="0 0 0", effect_name=effect, start_active="1")
        if effect == "rain":
            ent["cpoint1"] = "rain_cp1"
    VMF_PATH.write_text(vmf.export(inc_version=False), encoding="cp1251")
    print("added at", high, flush=True)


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
    # 完整 vbsp 会清零 HDR/PVS，这里把旧光照/可见性塞回去；雨不改变世界几何，旧数据仍可用
    old = BSP(BACKUP / f"{MAP}.bsp")
    hdr = old.lumps[BSP_LUMPS.LIGHTING_HDR].data
    pvs = old.lumps[BSP_LUMPS.VISIBILITY].data
    new = BSP(temp_bsp)
    print("new hdr/pvs", len(new.lumps[BSP_LUMPS.LIGHTING_HDR].data), len(new.lumps[BSP_LUMPS.VISIBILITY].data), flush=True)
    new.lumps[BSP_LUMPS.LIGHTING_HDR].data = hdr
    new.lumps[BSP_LUMPS.VISIBILITY].data = pvs
    # 完整 vbsp 会把内嵌 cubemap 的 pakfile 也清掉，沿用旧包，避免 cubemap 丢失
    old_pak = old.lumps[BSP_LUMPS.PAKFILE].data
    if old_pak:
        new.lumps[BSP_LUMPS.PAKFILE].data = old_pak
    new.save()
    print("restored hdr/pvs", len(BSP(temp_bsp).lumps[BSP_LUMPS.LIGHTING_HDR].data), len(BSP(temp_bsp).lumps[BSP_LUMPS.VISIBILITY].data), flush=True)
    shutil.copy2(temp_bsp, BSP_PATH)
    shutil.copy2(temp_bsp, GAME / "maps" / f"{MAP}.bsp")


def screenshot():
    subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
    time.sleep(2)
    subprocess.Popen([str(GAME_EXE), "-game", "left4dead2", "-novid", "-windowed", "-noborder", "-w", "1280", "-h", "720", "-condebug", "+map", MAP, "+r_drawparticles", "1"], cwd=str(GAME_EXE.parent))
    deadline = time.time() + 35
    while time.time() < deadline:
        p = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process left4dead2 -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowHandle -ne 0} | Select-Object -First 1).Id"], capture_output=True, text=True)
        if p.stdout.strip(): break
        time.sleep(2)
    time.sleep(55)
    p = subprocess.run(["pwsh", "-NoProfile", "-File", str(CAPTURE), "-Once"], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    line = next((x for x in p.stdout.splitlines() if x.startswith("SHOT:")), None)
    if not line: raise RuntimeError((p.stdout + p.stderr)[-800:])
    src = Path(re.match(r"SHOT:\s+(.+?)\s+\d+ B", line).group(1))
    dst = WORK / f"r80_rain_full_{MAP}.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)
    return str(dst)


def main():
    add_particles(); compile_full(); shot = screenshot()
    (WORK / "r80_rain_full.json").write_text(json.dumps({"map": MAP, "shot": shot}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
