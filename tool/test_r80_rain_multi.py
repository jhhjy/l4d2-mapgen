# -*- coding: utf-8 -*-
"""第80轮：在麦田 c2 上试多种雨粒子，带 console.log。"""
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
WORK = ROOT / "reports" / "compile_test" / "r80_rain_multi"
MAP = "wheat_c2"
VMF_PATH = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"
BACKUP = ROOT / "maps" / "r80_before"


def add_particles():
    shutil.copy2(BACKUP / f"{MAP}.vmf", VMF_PATH)
    shutil.copy2(BACKUP / f"{MAP}.bsp", BSP_PATH)
    vmf = VMF.parse(VMF_PATH)
    spawn = next(
        (ent["origin"] for ent in vmf.entities if ent["classname"] == "info_player_start"),
        "0 0 0",
    )
    # 清掉此前测试实体
    for ent in list(vmf.entities):
        if ent["classname"] in ("info_particle_system", "info_target"):
            vmf.entities.remove(ent)
    # 给需要 control point 的雨效果准备 target
    vmf.create_ent("info_target", targetname="rain_cp1", origin=spawn)
    effects = [
        ("rain", "rain_cp1"),
        ("rain_outer", "rain_cp1"),
        ("rain_sheet", ""),
        ("rain_intro", ""),
        ("rain_01", ""),
        ("rain_spot", ""),
        ("rain_stream_01", ""),
    ]
    for effect, cp in effects:
        ent = vmf.create_ent(
            "info_particle_system",
            origin=spawn,
            angles="0 0 0",
            effect_name=effect,
            start_active="1",
        )
        if cp:
            ent["cpoint1"] = cp
    VMF_PATH.write_text(vmf.export(inc_version=False), encoding="cp1251")
    print("added", [e[0] for e in effects], "spawn", spawn, flush=True)


def compile_onlyents():
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    temp_vmf = WORK / f"{MAP}.vmf"
    temp_bsp = WORK / f"{MAP}.bsp"
    shutil.copy2(VMF_PATH, temp_vmf)
    shutil.copy2(BSP_PATH, temp_bsp)
    p = subprocess.run(
        [str(VBSP), "-onlyents", "-game", str(GAME), str(temp_vmf)],
        cwd=str(VBSP.parent), capture_output=True, text=True,
    )
    (WORK / "vbsp_onlyents.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
    if p.returncode != 0:
        raise RuntimeError((p.stdout + p.stderr)[-800:])
    shutil.copy2(temp_bsp, BSP_PATH)
    shutil.copy2(temp_bsp, GAME / "maps" / f"{MAP}.bsp")
    b = BSP(temp_bsp)
    print("bsp", temp_bsp.stat().st_size, "hdr", len(b.lumps[BSP_LUMPS.LIGHTING_HDR].data), "pvs", len(b.lumps[BSP_LUMPS.VISIBILITY].data), "particles", sum(1 for e in b.ents.entities if e["classname"] == "info_particle_system"), flush=True)


def screenshot():
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
    time.sleep(2)
    subprocess.Popen(
        [str(GAME_EXE), "-game", "left4dead2", "-novid", "-windowed", "-noborder",
         "-w", "1280", "-h", "720", "-condebug", "+map", MAP],
        cwd=str(GAME_EXE.parent),
    )
    deadline = time.time() + 35
    while time.time() < deadline:
        p = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "(Get-Process left4dead2 -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowHandle -ne 0} | Select-Object -First 1).Id"],
                           capture_output=True, text=True)
        if p.stdout.strip():
            break
        time.sleep(2)
    time.sleep(55)
    p = subprocess.run(["pwsh", "-NoProfile", "-File", str(CAPTURE), "-Once"],
                       capture_output=True, text=True, encoding="utf-8", errors="ignore")
    line = next((x for x in p.stdout.splitlines() if x.startswith("SHOT:")), None)
    if not line:
        raise RuntimeError((p.stdout + p.stderr)[-800:])
    src = Path(re.match(r"SHOT:\s+(.+?)\s+\d+ B", line).group(1))
    dst = WORK / f"r80_rain_{MAP}.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)
    return str(dst)


def main():
    add_particles()
    compile_onlyents()
    shot = screenshot()
    log = GAME / "console.log"
    tail = log.read_text(encoding="utf-8", errors="ignore")[-5000:] if log.exists() else ""
    (WORK / "console_tail.txt").write_text(tail, encoding="utf-8")
    (WORK / "r80_rain_multi.json").write_text(json.dumps({"map": MAP, "shot": shot, "effects": ["rain", "rain_outer", "rain_sheet", "rain_intro", "rain_01", "rain_spot", "rain_stream_01"]}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("LOGTAIL\n" + tail[-1200:], flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
