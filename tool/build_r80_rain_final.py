# -*- coding: utf-8 -*-
"""第80轮：把三层屏幕雨 + 雨声正式装进 maze_c2 与 wheat_c2。

之前所有试验都在 reports/compile_test 下，本脚本才写回正式地图：
- 干净源：maps/r80_before/<map>.vmf
- 最终：maps/campaign/<map>.vmf、maps/campaign/<map>.bsp、游戏 maps/<map>.bsp
- 雨材质由 repack_campaign_vpks.py 打进 maze_campaign.vpk / wheat_campaign.vpk
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from srctools import VMF
from srctools.vmf import Output
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = GAME.parent / "bin" / "vbsp.exe"
CAMPAIGN = ROOT / "maps" / "campaign"
BEFORE = ROOT / "maps" / "r80_before"
BACKUP = ROOT / "maps" / "r80_rain_before_final"
WORK = ROOT / "reports" / "compile_test" / "r80_rain_install"

# 雨层统一：两张远雨 + 一张近雨；origin 必须高于地面 leaf，否则客户端收不到点实体
JOBS = {
    "maze_c2": {"origin": "1920 -200 1200", "sound": "1920 -200 32"},
    "wheat_c2": {"origin": "6200 6200 1551", "sound": "6200 6200 551"},
}


def build_one(name: str, origin: str, sound_pos: str) -> dict:
    WORK.mkdir(parents=True, exist_ok=True)
    BACKUP.mkdir(parents=True, exist_ok=True)
    # 备份当前正式版（试验版），不覆盖 r80_before
    for suffix in (".vmf", ".bsp"):
        for base in (CAMPAIGN / f"{name}{suffix}", GAME / "maps" / f"{name}{suffix}"):
            if not base.exists():
                continue
            dst = BACKUP / f"{name}{suffix}" if base.parent == CAMPAIGN else BACKUP / f"{name}_game{suffix}"
            shutil.copy2(base, dst)

    vmf = VMF.parse(BEFORE / f"{name}.vmf")
    for ent in list(vmf.entities):
        if ent["classname"] in ("func_precipitation", "env_screenoverlay", "ambient_generic"):
            vmf.entities.remove(ent)
    # 只留三层：far_1、far_2、near_1。四层在亮地面会显得过密。
    vmf.create_ent(
        "env_screenoverlay", targetname="rain_screen",
        OverlayName1="coord2map/rain_far_1", OverlayName2="coord2map/rain_far_2",
        OverlayName3="coord2map/rain_near_1",
        OverlayTime1="3600", OverlayTime2="3600", OverlayTime3="3600",
        origin=origin,
    )
    auto = vmf.create_ent("logic_auto")
    auto.outputs.append(Output("OnMapSpawn", "rain_screen", "StartOverlays", "", 0.0))
    # 雨声沿用 rain_min_test 已验证的参数：loop wav + radius 4000
    vmf.create_ent(
        "ambient_generic", targetname="rain_ambience", origin=sound_pos,
        message="ambient/ambience/rainscapes/crucial_waterrain_hard_loop.wav",
        health="10", radius="4000", pitch="100", spawnflags="0",
    )

    temp_vmf = WORK / f"{name}_final.vmf"
    temp_vmf.write_text(vmf.export(inc_version=False), encoding="cp1251")
    p = subprocess.run([str(VBSP), "-game", str(GAME), str(temp_vmf)], cwd=str(VBSP.parent), capture_output=True, text=True)
    (WORK / f"{name}_vbsp.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
    if p.returncode != 0:
        raise RuntimeError((p.stdout + p.stderr)[-1200:])
    built = WORK / f"{name}_final.bsp"
    # 完整 vbsp 会清零光照/PVS/PAKFILE，从 r80_before 回填；否则游戏退回主菜单
    src = BSP(BEFORE / f"{name}.bsp")
    b = BSP(built)
    for lump_name in ("LIGHTING", "LIGHTING_HDR", "VISIBILITY", "PAKFILE"):
        lump = getattr(BSP_LUMPS, lump_name)
        b.lumps[lump].data = src.lumps[lump].data
    b.save(built)
    shutil.copy2(built, CAMPAIGN / f"{name}.bsp")
    shutil.copy2(built, GAME / "maps" / f"{name}.bsp")
    shutil.copy2(temp_vmf, CAMPAIGN / f"{name}.vmf")
    info = {
        "map": name,
        "origin": origin,
        "sound": sound_pos,
        "bsp": built.stat().st_size,
        "hdr": len(b.lumps[BSP_LUMPS.LIGHTING_HDR].data),
        "pvs": len(b.lumps[BSP_LUMPS.VISIBILITY].data),
        "pak": len(b.lumps[BSP_LUMPS.PAKFILE].data),
        "overlay_layers": 3,
    }
    print(json.dumps(info, ensure_ascii=False), flush=True)
    return info


def main():
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    out = []
    for name, opts in JOBS.items():
        out.append(build_one(name, opts["origin"], opts["sound"]))
    (WORK / "r80_rain_install.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
