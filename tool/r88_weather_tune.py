# -*- coding: utf-8 -*-
"""R88 天气调参器：只改实体键，full vbsp 后回填旧 HDR/PVS/PAKFILE。

用途：在麦田 c2 上快速试官方暴雨参数、风暴天空盒和冷灰雾。
不会重建笔刷，不会重烘焙光照。
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = GAME.parent / "bin" / "vbsp.exe"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", default="wheat_c2")
    ap.add_argument("--type", default="6")
    ap.add_argument("--amount", default="150")
    ap.add_argument("--color", default="95 108 120")
    ap.add_argument("--minspeed", default="35")
    ap.add_argument("--maxspeed", default="60")
    ap.add_argument("--skyname", default="")
    ap.add_argument("--fogcolor", default="74 84 92")
    ap.add_argument("--fogstart", default="60")
    ap.add_argument("--fogend", default="2400")
    ap.add_argument("--fogdensity", default="0.95")
    ap.add_argument("--skyfog", default="1.0")
    args = ap.parse_args()
    name = args.map

    vmf_path = ROOT / "maps" / "campaign" / f"{name}.vmf"
    bsp_path = ROOT / "maps" / "campaign" / f"{name}.bsp"
    vmf = VMF.parse(vmf_path)

    rain = next((e for e in vmf.entities if e["classname"] == "func_precipitation"), None)
    if rain is None:
        raise RuntimeError("no func_precipitation")
    rain["preciptype"] = args.type
    rain["renderamt"] = args.amount
    rain["rendercolor"] = args.color
    rain["minSpeed"] = args.minspeed
    rain["maxSpeed"] = args.maxspeed

    if args.skyname:
        vmf.spawn["skyname"] = args.skyname

    for ent in vmf.entities:
        if ent["classname"] == "env_fog_controller":
            ent["fogcolor"] = args.fogcolor
            ent["fogcolor2"] = args.fogcolor
            ent["fogstart"] = args.fogstart
            ent["fogend"] = args.fogend
            ent["fogmaxdensity"] = args.fogdensity
        if ent["classname"] == "logic_auto":
            for out in ent.outputs:
                if out.input == "Set2DSkyboxFogFactor":
                    out.params = args.skyfog

    OUT = ROOT / "reports" / "compile_test" / "r88_weather_tune"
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

    ents = list(new.ents.entities)
    info = {
        "map": name, "bsp": tmp_bsp.stat().st_size, "entities": len(ents),
        "skyname": next((e.get("skyname") for e in ents if e["classname"] == "worldspawn"), ""),
        "preciptype": rain.get("preciptype"), "renderamt": rain.get("renderamt"),
        "rendercolor": rain.get("rendercolor"),
        "hdr": len(new.lumps[BSP_LUMPS.LIGHTING_HDR].data),
        "pvs": len(new.lumps[BSP_LUMPS.VISIBILITY].data),
    }
    (OUT / f"{name}.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
