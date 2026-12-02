# -*- coding: utf-8 -*-
"""第79轮：c1 阴影颜色/距离软调对照。"""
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
WORK = ROOT / "reports" / "compile_test" / "r79_shadow_soft"
MAP = "skyscraper_c1"
VMF_PATH = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"


def set_shadow():
    vmf = VMF.parse(VMF_PATH)
    for ent in vmf.entities:
        if ent["classname"] == "shadow_control":
            ent["color"] = "142 148 158"
            ent["distance"] = "64"
            break
    VMF_PATH.write_text(vmf.export(inc_version=False), encoding="cp1251")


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
    print("size", temp_bsp.stat().st_size, "hdr", len(b.lumps[BSP_LUMPS.LIGHTING_HDR].data), "pvs", len(b.lumps[BSP_LUMPS.VISIBILITY].data), flush=True)


def screenshot():
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
    time.sleep(2)
    subprocess.Popen(
        [str(GAME_EXE), "-game", "left4dead2", "-novid", "-windowed", "-noborder",
         "-w", "1280", "-h", "720", "+map", MAP],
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
    dst = WORK / "r79_shadow_soft.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)
    return str(dst)


def main():
    set_shadow()
    compile_onlyents()
    shot = screenshot()
    (WORK / "r79_shadow_soft.json").write_text(json.dumps({"map": MAP, "shot": shot}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
