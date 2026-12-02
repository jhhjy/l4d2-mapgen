# -*- coding: utf-8 -*-
"""第79轮阴影控制试验：c1 恢复备份后加 shadow_control，只做 onlyents。"""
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
GAME_ROOT = GAME.parent
VBSP = GAME_ROOT / "bin" / "vbsp.exe"
GAME_EXE = GAME_ROOT / "left4dead2.exe"
CAPTURE = ROOT / "tool" / "capture-game.ps1"
WORK = ROOT / "reports" / "compile_test" / "r79_shadow_test"
BACKUP = ROOT / "maps" / "r79_before"
MAP = "skyscraper_c1"
VMF_PATH = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"


def restore():
    shutil.copy2(BACKUP / f"{MAP}.vmf", VMF_PATH)
    shutil.copy2(BACKUP / f"{MAP}.bsp", BSP_PATH)
    shutil.copy2(BACKUP / f"{MAP}.bsp", GAME / "maps" / f"{MAP}.bsp")


def add_shadow():
    vmf = VMF.parse(VMF_PATH)
    spawn = next(
        (ent["origin"] for ent in vmf.entities if ent["classname"] == "info_player_start"),
        "0 0 0",
    )
    for ent in vmf.entities:
        if ent["classname"] == "color_correction":
            vmf.entities.remove(ent)
    if not any(ent["classname"] == "shadow_control" for ent in vmf.entities):
        vmf.create_ent(
            "shadow_control",
            origin=spawn,
            angles="80 30 0",
            color="92 98 108",
            distance="72",
            disableallshadows="0",
            enableshadowsfromlocallights="0",
        )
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
    if p.returncode != 0 or not temp_bsp.exists():
        raise RuntimeError(f"vbsp failed rc={p.returncode}\n{(p.stdout + p.stderr)[-800:]}")
    shutil.copy2(temp_bsp, BSP_PATH)
    shutil.copy2(temp_bsp, GAME / "maps" / f"{MAP}.bsp")
    b = BSP(temp_bsp)
    ents = b.ents.entities
    shadows = [e for e in ents if e["classname"] == "shadow_control"]
    hdr = len(b.lumps[BSP_LUMPS.LIGHTING_HDR].data)
    vis = len(b.lumps[BSP_LUMPS.VISIBILITY].data)
    print("bsp", temp_bsp.stat().st_size, "hdr", hdr, "pvs", vis, "shadow", len(shadows), flush=True)
    for e in shadows:
        print("shadow_ent", dict(e), flush=True)
    return {"bsp_size": temp_bsp.stat().st_size, "hdr_len": hdr, "vis_len": vis, "shadow": len(shadows)}


def screenshot():
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
    time.sleep(2)
    subprocess.Popen(
        [str(GAME_EXE), "-game", "left4dead2", "-novid", "-windowed", "-noborder",
         "-w", "1280", "-h", "720", "+map", MAP],
        cwd=str(GAME_ROOT),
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
    print(p.stdout[-500:], flush=True)
    line = next((x for x in p.stdout.splitlines() if x.startswith("SHOT:")), None)
    if not line:
        raise RuntimeError("capture failed\n" + (p.stdout + p.stderr)[-800:])
    src = Path(re.match(r"SHOT:\s+(.+?)\s+\d+ B", line).group(1))
    dst = WORK / "r79_shadow_test.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)
    return str(dst)


def main():
    restore()
    add_shadow()
    info = compile_onlyents()
    shot = screenshot()
    summary = {"map": MAP, **info, "shot": shot}
    (WORK / "r79_shadow_test.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE", json.dumps(summary, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
