# -*- coding: utf-8 -*-
"""R89：高楼/城市图室外雨。

沿用已验证的 `func_precipitation type6 + stock warp_rain2`；
不套麦田暗天空、不加 env_wind（已实拍发现风会把地面杂物吹上天）。
"""
from __future__ import annotations

import argparse
import copy
import json
import shutil
import subprocess
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = GAME.parent / "bin" / "vbsp.exe"
OUT = ROOT / "reports" / "compile_test" / "r89_urban_rain"
NUT = ROOT / "scripts" / "vscripts" / "r88_weather_urban.nut"

NUT_TEXT = r'''// R89 城市室外阵雨：保留城市原天空，只做 clear/light/mid/heavy 雨量
phases <- [
    { name = "clear", den = 0,   min = 10, max = 20 },
    { name = "light", den = 45,  min = 12, max = 28 },
    { name = "mid",   den = 90,  min = 16, max = 32 },
    { name = "heavy", den = 140, min = 24, max = 42 }
];

phaseIndex <- 2;
phaseEnd <- 0.0;

function ApplyPhase() {
    local p = phases[phaseIndex % phases.len()];
    EntFire("rain", "AddOutput", "renderamt " + p.den, 0, null);
    if (p.den > 0) {
        EntFire("r88_rain_loop", "PlaySound", "", 0, null);
    } else {
        EntFire("r88_rain_loop", "StopSound", "", 0, null);
    }
    local dur = p.min + RandomInt(0, p.max - p.min);
    phaseEnd = Time() + dur;
    printl("[r88 urban] " + p.name + " renderamt=" + p.den + " dur=" + dur);
}

function WeatherThink() {
    if (Time() >= phaseEnd) {
        phaseIndex++;
        ApplyPhase();
    }
    return 0.5;
}

function OnPostSpawn() {
    ApplyPhase();
    AddThinkToEnt(self, "WeatherThink");
}
'''


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", default="skyscraper_c1")
    args = ap.parse_args()
    name = args.map
    vmf_path = ROOT / "maps" / "campaign" / f"{name}.vmf"
    bsp_path = ROOT / "maps" / "campaign" / f"{name}.bsp"
    if not bsp_path.exists():
        bsp_path = ROOT / "maps" / f"{name}.bsp"
    vmf = VMF.parse(vmf_path)

    for ent in list(vmf.entities):
        if ent.get("targetname", "") in {"rain", "r88_rain_loop", "r88_urban_weather_script"}:
            vmf.entities.remove(ent)

    src = VMF.parse(ROOT / "maps" / "campaign" / "wheat_c2.vmf")
    rain = copy.deepcopy(next(e for e in src.entities if e["classname"] == "func_precipitation"))
    rain["targetname"] = "rain"
    rain["preciptype"] = "6"
    rain["rendercolor"] = "110 125 140"
    rain["renderamt"] = "90"
    rain["minSpeed"] = "30"
    rain["maxSpeed"] = "50"
    rain["origin"] = "0 0 0"
    vmf.entities.append(rain)

    # 城市图高度大，雨声放在地图中心上方即可
    mins = 1e9; maxs = -1e9
    for solid in list(vmf.brushes) + [s for e in vmf.entities for s in e.solids]:
        mn, mx = solid.get_bbox()
        mins = min(mins, mn.z); maxs = max(maxs, mx.z)
    vmf.create_ent(
        "ambient_generic", targetname="r88_rain_loop",
        origin="0 0 0",
        message="ambient/ambience/rainscapes/crucial_waterrain_hard_loop.wav",
        health="10", radius="8000", pitch="100", spawnflags="49", StartSilent="1",
    )
    vmf.create_ent(
        "logic_script", targetname="r88_urban_weather_script",
        vscripts="r88_weather_urban", origin="0 0 0",
    )

    OUT.mkdir(parents=True, exist_ok=True)
    work = OUT / name
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    tmp_vmf = work / f"{name}.vmf"
    tmp_bsp = work / f"{name}.bsp"
    tmp_vmf.write_text(vmf.export(inc_version=False), encoding="cp1251")
    p = subprocess.run([str(VBSP), "-game", str(GAME), str(tmp_vmf)],
                       cwd=str(VBSP.parent), capture_output=True, text=True,
                       encoding="utf-8", errors="ignore")
    (work / "vbsp_full.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
    if p.returncode != 0 or not tmp_bsp.exists():
        raise RuntimeError((p.stdout + p.stderr)[-2500:])

    old = BSP(str(bsp_path))
    new = BSP(str(tmp_bsp))
    for lump in ("LIGHTING", "LIGHTING_HDR", "VISIBILITY", "PAKFILE"):
        new.lumps[getattr(BSP_LUMPS, lump)].data = old.lumps[getattr(BSP_LUMPS, lump)].data
    new.save(str(tmp_bsp))
    shutil.copy2(tmp_bsp, bsp_path)
    shutil.copy2(tmp_bsp, GAME / "maps" / f"{name}.bsp")
    shutil.copy2(tmp_vmf, vmf_path)

    NUT.parent.mkdir(parents=True, exist_ok=True)
    NUT.write_text(NUT_TEXT, encoding="utf-8")
    shutil.copy2(NUT, GAME / "scripts" / "vscripts" / "r88_weather_urban.nut")

    ents = list(new.ents.entities)
    info = {
        "map": name,
        "bsp": tmp_bsp.stat().st_size,
        "entities": len(ents),
        "rain": next((e.get("renderamt") for e in ents if e["classname"] == "func_precipitation"), None),
        "script": sum(1 for e in ents if e["classname"] == "logic_script" and e.get("vscripts") == "r88_weather_urban"),
        "hdr": len(new.lumps[BSP_LUMPS.LIGHTING_HDR].data),
        "pvs": len(new.lumps[BSP_LUMPS.VISIBILITY].data),
    }
    (OUT / f"{name}.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()

