# -*- coding: utf-8 -*-
"""R88 天气返工：删掉三层屏幕雨，改回世界空间 func_precipitation 体积雨。

只先改 wheat_c2 做视觉验证：
- 移除 env_screenoverlay rain_screen 和触发它的 logic_auto 输出；
- 加一个覆盖全图的 func_precipitation 笔刷，preciptype=0（普通雨）；
- full vbsp 后回填旧 HDR/PVS/PAKFILE，避免重新烘焙整图光照。
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS
from srctools.math import Vec
from srctools.vmf import Side, Solid

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = GAME.parent / "bin" / "vbsp.exe"
BACKUP = ROOT / "maps" / "r88_weather_before"
OUT = ROOT / "reports" / "compile_test" / "r88_true_rain"


def map_bbox(vmf: VMF) -> tuple[Vec, Vec]:
    mins = Vec(1e9, 1e9, 1e9)
    maxs = Vec(-1e9, -1e9, -1e9)
    for solid in list(vmf.brushes):
        mn, mx = solid.get_bbox()
        for i in range(3):
            mins[i] = min(mins[i], mn[i])
            maxs[i] = max(maxs[i], mx[i])
    for ent in vmf.entities:
        for solid in ent.solids:
            mn, mx = solid.get_bbox()
            for i in range(3):
                mins[i] = min(mins[i], mn[i])
                maxs[i] = max(maxs[i], mx[i])
    return mins, maxs


def make_rain_brush(vmf: VMF, mins: Vec, maxs: Vec) -> Solid:
    # 必须落在封闭世界内部；贴着 worldspawn 包围盒会被 vbsp 当成外部笔刷剔除。
    pad = 64
    x0, y0, z0 = mins.x + pad, mins.y + pad, mins.z + pad
    x1, y1, z1 = maxs.x - pad, maxs.y - pad, maxs.z - pad
    solid = Solid(vmf)
    solid.id = 7053
    solid.sides = []
    faces = [
        ((x0, y0, z0), (x0, y1, z0), (x1, y1, z0)),  # 底 -Z
        ((x0, y0, z1), (x1, y1, z1), (x0, y1, z1)),  # 顶 +Z
        ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1)),  # 南 -Y
        ((x0, y1, z0), (x0, y1, z1), (x1, y1, z1)),  # 北 +Y
        ((x0, y0, z0), (x0, y0, z1), (x0, y1, z1)),  # 西 -X
        ((x1, y0, z0), (x1, y1, z0), (x1, y0, z1)),  # 东 +X
    ]
    for idx, pts in enumerate(faces, start=7061):
        # VMF 笔刷面的 plane 法线朝笔刷内部，必须把点序反过来，否则 vbsp 会判成
        # “no visible sides”并把整个雨体积删掉。
        side = Side(vmf, [Vec(*p) for p in pts[::-1]], mat="TOOLS/TOOLSTRIGGER")
        side.id = idx
        solid.sides.append(side)
    return solid


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--map", default="wheat_c2")
    args = parser.parse_args()
    name = args.map
    vmf_path = ROOT / "maps" / "campaign" / f"{name}.vmf"
    bsp_path = ROOT / "maps" / "campaign" / f"{name}.bsp"
    BACKUP.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for suffix, src in ((".vmf", vmf_path), (".bsp", bsp_path)):
        dst = BACKUP / f"{name}{suffix}"
        if not dst.exists():
            shutil.copy2(src, dst)

    vmf = VMF.parse(vmf_path)
    # 删掉所有屏幕雨
    for ent in list(vmf.entities):
        if ent["classname"] == "env_screenoverlay":
            vmf.entities.remove(ent)
    for ent in list(vmf.entities):
        if ent["classname"] == "logic_auto":
            for out in list(ent.outputs):
                if out.output == "StartOverlays" or out.target == "rain_screen":
                    ent.outputs.remove(out)
    # 旧的降水笔刷一并清掉，避免叠两层
    for ent in list(vmf.entities):
        if ent["classname"] in ("func_precipitation", "func_precipitation_blocker"):
            vmf.entities.remove(ent)

    mins, maxs = map_bbox(vmf)
    rain = vmf.create_ent(
        "func_precipitation", targetname="r88_true_rain",
        preciptype="4", rendercolor="100 130 150", renderamt="100",
        minSpeed="40", maxSpeed="60",
        origin="0 0 0",
    )
    rain.solids.append(make_rain_brush(vmf, mins, maxs))
    # 雨声：不覆盖已存在的雨声
    if not any("rain" in ent.get("message", "").lower() for ent in vmf.entities
               if ent["classname"] == "ambient_generic"):
        vmf.create_ent(
            "ambient_generic", targetname="r88_rain_ambience",
            origin=f"{(mins.x + maxs.x) / 2:.1f} {(mins.y + maxs.y) / 2:.1f} {mins.z + 100:.1f}",
            message="ambient/ambience/rainscapes/crucial_waterrain_hard_loop.wav",
            health="10", radius="5000", pitch="100", spawnflags="0",
        )
    # 风暴风场：全局，带随机阵风，让雨丝方向不再固定
    if not any(ent["classname"] == "env_wind" for ent in vmf.entities):
        vmf.create_ent(
            "env_wind", targetname="r88_wind", windradius="-1",
            origin=f"{(mins.x + maxs.x) / 2:.1f} {(mins.y + maxs.y) / 2:.1f} {maxs.z:.1f}",
            angles="0 -135 0", minwind="30", maxwind="70",
            mingust="60", maxgust="130", mingustdelay="8",
            maxgustdelay="20", gustduration="5", gustdirchange="30",
        )
    # 冷灰雨雾：只改雾色，不动已经烘焙的光照/HDR
    for ent in vmf.entities:
        if ent["classname"] == "env_fog_controller":
            ent["fogcolor"] = "104 116 126"
            ent["fogcolor2"] = "104 116 126"
            ent["fogstart"] = "180"
            ent["fogend"] = "4200"
            ent["fogmaxdensity"] = "0.82"
            break
    # 让 2D 天空盒也吃雾色；原图这里是 0.7，雨幕下天空仍然发白。
    for ent in vmf.entities:
        if ent["classname"] == "logic_auto":
            for out in ent.outputs:
                if out.input == "Set2DSkyboxFogFactor":
                    out.params = "0.95"

    work = OUT / name
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    tmp_vmf = work / f"{name}.vmf"
    tmp_bsp = work / f"{name}.bsp"
    tmp_vmf.write_text(vmf.export(inc_version=False), encoding="cp1251")
    p = subprocess.run([str(VBSP), "-game", str(GAME), str(tmp_vmf)], cwd=str(VBSP.parent),
                       capture_output=True, text=True, encoding="utf-8", errors="ignore")
    (work / "vbsp_full.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
    if p.returncode != 0 or not tmp_bsp.exists():
        raise RuntimeError((p.stdout + p.stderr)[-1500:])
    old = BSP(str(bsp_path))
    new = BSP(str(tmp_bsp))
    for lump in ("LIGHTING", "LIGHTING_HDR", "VISIBILITY", "PAKFILE"):
        new.lumps[getattr(BSP_LUMPS, lump)].data = old.lumps[getattr(BSP_LUMPS, lump)].data
    new.save(str(tmp_bsp))
    shutil.copy2(tmp_bsp, bsp_path)
    shutil.copy2(tmp_bsp, GAME / "maps" / f"{name}.bsp")
    shutil.copy2(tmp_vmf, vmf_path)
    info = {
        "map": name, "bbox_min": list(mins), "bbox_max": list(maxs),
        "bsp": tmp_bsp.stat().st_size,
        "hdr": len(new.lumps[BSP_LUMPS.LIGHTING_HDR].data),
        "pvs": len(new.lumps[BSP_LUMPS.VISIBILITY].data),
        "screen_overlays": sum(1 for e in vmf.entities if e["classname"] == "env_screenoverlay"),
        "precipitation": sum(1 for e in vmf.entities if e["classname"] == "func_precipitation"),
    }
    (OUT / f"{name}.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
