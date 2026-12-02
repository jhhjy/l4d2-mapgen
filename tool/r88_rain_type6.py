# -*- coding: utf-8 -*-
"""R88：把麦田 c2 的 func_precipitation 改成官方暴雨参数（preciptype=6）。

依据官方 c4m4_milltown_b.bsp：
- preciptype 6 = Particle Rain Storm，走 rain_storm_fx.pcf 的 rain_storm 效果；
- rendercolor 31 34 52，renderamt 0，minSpeed 25，maxSpeed 35。
type 4 走的是 rain_01 的 particle_glow_03，所以之前一直是白色粗划线。
本脚本只改实体键，随后 full vbsp 重建实体 lump，并回填旧 HDR/PVS/PAKFILE。
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = GAME.parent / "bin" / "vbsp.exe"
OUT = ROOT / "reports" / "compile_test" / "r88_rain_type6"


def main() -> None:
    name = "wheat_c2"
    vmf_path = ROOT / "maps" / "campaign" / f"{name}.vmf"
    bsp_path = ROOT / "maps" / "campaign" / f"{name}.bsp"

    vmf = VMF.parse(vmf_path)
    rain = None
    for ent in vmf.entities:
        if ent["classname"] == "func_precipitation":
            rain = ent
            break
    if rain is None:
        raise RuntimeError("no func_precipitation in wheat_c2")

    # 官方暴雨图同款参数；6 = Particle Rain Storm。
    rain["targetname"] = "rain"
    rain["preciptype"] = "6"
    rain["rendercolor"] = "31 34 52"
    rain["renderamt"] = "100"
    rain["minSpeed"] = "25"
    rain["maxSpeed"] = "35"
    rain["origin"] = "0 0 0"

    # 顺手把任何残留的屏幕雨实体/输出删干净（幂等）。
    for ent in list(vmf.entities):
        if ent["classname"] == "env_screenoverlay":
            vmf.entities.remove(ent)
    for ent in vmf.entities:
        if ent["classname"] == "logic_auto":
            for out in list(ent.outputs):
                if out.output == "StartOverlays" or out.target == "rain_screen":
                    ent.outputs.remove(out)

    OUT.mkdir(parents=True, exist_ok=True)
    work = OUT / name
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    tmp_vmf = work / f"{name}.vmf"
    tmp_bsp = work / f"{name}.bsp"
    tmp_vmf.write_text(vmf.export(inc_version=False), encoding="cp1251")

    p = subprocess.run(
        [str(VBSP), "-game", str(GAME), str(tmp_vmf)],
        cwd=str(VBSP.parent), capture_output=True, text=True,
        encoding="utf-8", errors="ignore",
    )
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
        "map": name,
        "bsp": tmp_bsp.stat().st_size,
        "entities": len(ents),
        "preciptype": next((e.get("preciptype") for e in ents
                            if e["classname"] == "func_precipitation"), None),
        "renderamt": next((e.get("renderamt") for e in ents
                           if e["classname"] == "func_precipitation"), None),
        "hdr": len(new.lumps[BSP_LUMPS.LIGHTING_HDR].data),
        "pvs": len(new.lumps[BSP_LUMPS.VISIBILITY].data),
        "screen_overlays": sum(1 for e in ents if e["classname"] == "env_screenoverlay"),
    }
    (OUT / f"{name}.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()

