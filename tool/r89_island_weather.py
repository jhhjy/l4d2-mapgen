# -*- coding: utf-8 -*-
"""R89：海岛“热带阵雨”天气。

关键点：保留海岛原有蓝天和雾，只增加 type6 雨、雨声和轻量 VScript；
不套麦田风暴的暗天空、不加大范围 heavy 雷电，避免把海岛白天压黑。
"""
from __future__ import annotations

import argparse
import copy
import json
import shutil
import subprocess
from pathlib import Path

from srctools import VMF
from srctools.vmf import Side, Solid
from srctools.bsp import BSP, BSP_LUMPS
from srctools.math import Vec

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = GAME.parent / "bin" / "vbsp.exe"
OUT = ROOT / "reports" / "compile_test" / "r89_island_weather"
NUT = ROOT / "scripts" / "vscripts" / "r88_weather_island.nut"

NUT_TEXT = r'''// R89 海岛热带阵雨：保留蓝天，只做轻/中/大雨，不打雷
phases <- [
    { name = "clear", den = 0,   min = 10, max = 22 },
    { name = "light", den = 35,  min = 12, max = 28 },
    { name = "mid",   den = 80,  min = 16, max = 34 },
    { name = "heavy", den = 120, min = 25, max = 45 }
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
    printl("[r88 island] " + p.name + " renderamt=" + p.den + " dur=" + dur);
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
    ap.add_argument("--map", default="island_c2")
    args = ap.parse_args()
    name = args.map
    vmf_path = ROOT / "maps" / "campaign" / f"{name}.vmf"
    bsp_path = ROOT / "maps" / "campaign" / f"{name}.bsp"
    vmf = VMF.parse(vmf_path)

    # 只清理自己的天气实体，保留 r88_island_* 等既有细节
    weather_targets = {"r88_wind", "r88_rain_loop", "r88_island_weather_script"}
    for ent in list(vmf.entities):
        if ent.get("targetname", "") in weather_targets:
            vmf.entities.remove(ent)
        if ent["classname"] == "env_screenoverlay":
            vmf.entities.remove(ent)

    # 海岛不是一张单区域图，整块 15600 宽的 func_precipitation 会被 PVS
    # 当成单点实体裁掉，导致某些室外机位完全看不到雨。
    # 改用 16 个 3600×3600 的分区雨刷，直接复制已验证的麦田雨刷再缩放。
    for ent in list(vmf.entities):
        if ent["classname"] == "func_precipitation":
            vmf.entities.remove(ent)
    src_vmf = VMF.parse(ROOT / "maps" / "campaign" / "wheat_c2.vmf")
    src_solid = next(e for e in src_vmf.entities if e["classname"] == "func_precipitation").solids[0]
    for zx in range(-2, 2):
        for zy in range(-2, 2):
            x0, y0 = zx * 3600, zy * 3600
            x1, y1 = x0 + 3600, y0 + 3600
            z0, z1 = -352, 4536
            solid = src_solid.copy(vmf_file=vmf)
            for side in solid.sides:
                pts = []
                for pt in side.planes:
                    pts.append(Vec(x1 if pt.x > 0 else x0,
                                   y1 if pt.y > 0 else y0,
                                   z1 if pt.z > 0 else z0))
                side.planes = pts
            rain = vmf.create_ent(
                "func_precipitation", targetname="rain",
                preciptype="6", rendercolor="150 170 190", renderamt="80",
                minSpeed="28", maxSpeed="48",
                origin="0 0 0",
            )
            rain.solids.append(solid)
    # 保留原 skyname / 原 env_fog_controller 参数，不再套风暴暗天空
    mins = Vec(1e9, 1e9, 1e9)
    maxs = Vec(-1e9, -1e9, -1e9)
    for solid in list(vmf.brushes) + [s for e in vmf.entities for s in e.solids]:
        mn, mx = solid.get_bbox()
        for i in range(3):
            mins[i] = min(mins[i], mn[i])
            maxs[i] = max(maxs[i], mx[i])
    cx, cy = (mins.x + maxs.x) / 2, (mins.y + maxs.y) / 2


    vmf.create_ent(
        "ambient_generic", targetname="r88_rain_loop",
        origin=f"{cx:.0f} {cy:.0f} {maxs.z - 200:.0f}",
        message="ambient/ambience/rainscapes/crucial_waterrain_hard_loop.wav",
        health="10", radius="6000", pitch="100", spawnflags="49", StartSilent="1",
    )
    vmf.create_ent(
        "logic_script", targetname="r88_island_weather_script",
        vscripts="r88_weather_island", origin=f"{cx:.0f} {cy:.0f} {maxs.z - 100:.0f}",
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
    shutil.copy2(NUT, GAME / "scripts" / "vscripts" / "r88_weather_island.nut")

    ents = list(new.ents.entities)
    info = {
        "map": name,
        "bsp": tmp_bsp.stat().st_size,
        "entities": len(ents),
        "rain": next((e.get("renderamt") for e in ents
                       if e["classname"] == "func_precipitation"), None),
        "script": sum(1 for e in ents if e["classname"] == "logic_script"
                      and e.get("vscripts") == "r88_weather_island"),
        "hdr": len(new.lumps[BSP_LUMPS.LIGHTING_HDR].data),
        "pvs": len(new.lumps[BSP_LUMPS.VISIBILITY].data),
    }
    (OUT / f"{name}.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()








