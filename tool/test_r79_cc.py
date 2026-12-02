# -*- coding: utf-8 -*-
"""第79轮颜色校正链路试验：c1 加一个极端红 LUT，只做 onlyents。"""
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
WORK = ROOT / "reports" / "compile_test" / "r79_cc_test"
MAP = "skyscraper_c1"
VMF_PATH = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"
LUT = GAME / "materials" / "correction" / "cc_r79_test.raw"


def make_test_lut():
    # 32×32×32，每项 RGB 三字节；全红便于肉眼确认链路。
    # L4D2 的 HDR 地图读取同名 .pwl.raw，测试时两份都放。
    LUT.parent.mkdir(parents=True, exist_ok=True)
    payload = bytes([255, 0, 0]) * (32 ** 3)
    LUT.write_bytes(payload)
    LUT.with_name("cc_r79_test.pwl.raw").write_bytes(payload)


def add_entity():
    vmf = VMF.parse(VMF_PATH)
    spawn = next(
        (ent["origin"] for ent in vmf.entities if ent["classname"] == "info_player_start"),
        "0 0 0",
    )
    for ent in vmf.entities:
        if ent["classname"] == "color_correction":
            ent["filename"] = "materials/correction/cc_r79_test.raw"
            ent["spawnflags"] = "2"
            ent["origin"] = spawn
            ent["minfalloff"] = "0.0"
            ent["maxfalloff"] = "-1"
            ent["maxweight"] = "1.0"
            break
    else:
        vmf.create_ent(
            "color_correction",
            origin=spawn,
            filename="materials/correction/cc_r79_test.raw",
            spawnflags="2",
            minfalloff="0.0",
            maxfalloff="-1",
            maxweight="1.0",
        )
    VMF_PATH.write_text(vmf.export(inc_version=False), encoding="cp1251")


def compile_onlyents():
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    temp_vmf = WORK / f"{MAP}.vmf"
    shutil.copy2(VMF_PATH, temp_vmf)
    temp_bsp = WORK / f"{MAP}.bsp"
    # -onlyents 是增量更新，必须让目标目录先有旧 BSP。
    shutil.copy2(BSP_PATH, temp_bsp)
    p = subprocess.run(
        [str(VBSP), "-onlyents", "-game", str(GAME), str(temp_vmf)],
        cwd=str(VBSP.parent), capture_output=True, text=True,
    )
    (WORK / "vbsp_onlyents.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
    temp_bsp = WORK / f"{MAP}.bsp"
    if p.returncode != 0 or not temp_bsp.exists():
        raise RuntimeError(f"vbsp failed rc={p.returncode}\n{(p.stdout+p.stderr)[-800:]}")
    shutil.copy2(temp_bsp, BSP_PATH)
    shutil.copy2(temp_bsp, GAME / "maps" / f"{MAP}.bsp")
    b = BSP(temp_bsp)
    ents = b.ents.entities
    cc = [e for e in ents if e["classname"] == "color_correction"]
    hdr = len(b.lumps[BSP_LUMPS.LIGHTING_HDR].data)
    vis = len(b.lumps[BSP_LUMPS.VISIBILITY].data)
    print("bsp", temp_bsp.stat().st_size, "hdr", hdr, "pvs", vis, "cc", len(cc), flush=True)
    for e in cc:
        print("cc_ent", {k: e[k] for k in e.keys() if k in ("filename", "spawnflags", "minfalloff", "maxfalloff")}, flush=True)
    return {"bsp_size": temp_bsp.stat().st_size, "hdr_len": hdr, "vis_len": vis, "cc": len(cc)}


def screenshot():
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
    time.sleep(2)
    subprocess.Popen(
        [str(GAME_EXE), "-game", "left4dead2", "-novid", "-windowed", "-noborder",
         "-w", "1280", "-h", "720",
         "+mat_colorcorrection", "1", "+mat_hdr_level", "2", "+map", MAP],
        cwd=str(GAME_ROOT),
    )
    # 等窗口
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
    dst = WORK / "r79_cc_test.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)
    return str(dst)


def main():
    make_test_lut()
    add_entity()
    info = compile_onlyents()
    shot = screenshot()
    summary = {"map": MAP, "lut_test": "red", **info, "shot": shot}
    (WORK / "r79_cc_test.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE", json.dumps(summary, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
