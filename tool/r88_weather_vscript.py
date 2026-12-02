# -*- coding: utf-8 -*-
"""R88 天气（VScript 版）：用 coord2map 的随机天气思路，替代不可靠的 logic_timer 链。

- 开局随机落在 clear/light/mid/heavy 任一阶段；
- 每个阶段时长随机，heavy 45-90s，clear 12-30s；
- heavy 时每 5-12s 来一次雷击，每次 1-3 组闪+雷，雨停自然停雷；
- func_precipitation 使用官方 type6，stock 材质，不覆盖 rain/warp 材质；
- 天空/雾/风沿用本轮冷灰风暴参数。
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
from srctools.math import Vec

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = GAME.parent / "bin" / "vbsp.exe"
OUT = ROOT / "reports" / "compile_test" / "r88_weather_vscript"
NUT = ROOT / "scripts" / "vscripts" / "r88_weather.nut"


NUT_TEXT = r'''// R88 随机天气：开局阶段随机、阶段时长随机、每次雷击数量随机
phases <- [
    { name = "clear", den = 0,   min = 8,  max = 18, storm = false },
    { name = "light", den = 60,  min = 12, max = 30, storm = false },
    { name = "mid",   den = 130, min = 18, max = 40, storm = false },
    { name = "heavy", den = 220, min = 45, max = 80, storm = true  }
];

phaseIndex <- RandomInt(0, phases.len() - 1);
phaseEnd <- 0.0;
nextStrike <- 0.0;

function ApplyPhase() {
    local p = phases[phaseIndex % phases.len()];
    EntFire("rain", "AddOutput", "renderamt " + p.den, 0, null);
    if (p.den > 0) {
        EntFire("r88_rain_loop", "PlaySound", "", 0, null);
    } else {
        EntFire("r88_rain_loop", "StopSound", "", 0, null);
    }
    EntFire("storm_timer", "Disable", "", 0, null);
    local dur = p.min + RandomInt(0, p.max - p.min);
    phaseEnd = Time() + dur;
    nextStrike = Time();
    printl("[r88 weather] " + p.name + " renderamt=" + p.den + " dur=" + dur);
}

function Strike() {
    local bolts = ["storm_bolt_1", "storm_bolt_2", "storm_bolt_3",
                   "storm_bolt_4", "storm_bolt_5", "storm_bolt_6"];
    local thunders = ["storm_thunder_far", "storm_thunder_mid", "storm_thunder_near"];
    local n = RandomInt(1, 3); // 每次 1~3 道雷
    printl("[r88 storm] strike n=" + n);
    for (local i = 0; i < n; i++) {
        local d = i * 0.55;
        local bolt = bolts[RandomInt(0, bolts.len() - 1)];
        local th = thunders[RandomInt(0, thunders.len() - 1)];
        EntFire(bolt, "Start", "", d, null);
        EntFire(bolt, "Stop", "", d + 1.10, null);
        EntFire(th, "PlaySound", "", d + 0.25, null);
    }
}

function WeatherThink() {
    if (Time() >= phaseEnd) {
        phaseIndex++;
        ApplyPhase();
    }
    local p = phases[phaseIndex % phases.len()];
    if (p.storm && Time() >= nextStrike) {
        Strike();
        nextStrike = Time() + RandomFloat(5.0, 12.0);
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
    ap.add_argument("--map", default="wheat_c2")
    args = ap.parse_args()
    name = args.map
    vmf_path = ROOT / "maps" / "campaign" / f"{name}.vmf"
    bsp_path = ROOT / "maps" / "campaign" / f"{name}.bsp"
    vmf = VMF.parse(vmf_path)

    # 清掉旧 R88 天气/闪电实体，保证可重复执行；不能误删 r88_island_* 这类地图细节
    weather_targets = {
        "r88_wind", "r88_rain_loop", "r88_weather_script", "rain_ambience",
        "storm_timer",
    }
    for ent in list(vmf.entities):
        t = ent.get("targetname", "")
        if (t in weather_targets
                or t.startswith(("storm_bolt", "storm_thunder"))):
            vmf.entities.remove(ent)
        if ent["classname"] == "env_screenoverlay":
            vmf.entities.remove(ent)
    for ent in vmf.entities:
        if ent["classname"] == "logic_auto":
            for out in list(ent.outputs):
                if out.output == "StartOverlays" or out.target == "rain_screen":
                    ent.outputs.remove(out)

    rain = next((e for e in vmf.entities if e["classname"] == "func_precipitation"), None)
    if rain is None:
        # c1/c3 没有自带降雨体：从已验证可用的 c2 复制整块降雨刷子
        src_vmf = VMF.parse(ROOT / "maps" / "campaign" / "wheat_c2.vmf")
        src_rain = next((e for e in src_vmf.entities
                         if e["classname"] == "func_precipitation"), None)
        if src_rain is None:
            raise RuntimeError("no func_precipitation in wheat_c2 source")
        rain = copy.deepcopy(src_rain)
        vmf.entities.append(rain)
    rain["targetname"] = "rain"
    rain["preciptype"] = "6"
    rain["rendercolor"] = "105 120 135"
    rain["renderamt"] = "0"
    rain["minSpeed"] = "30"
    rain["maxSpeed"] = "50"
    rain["origin"] = "0 0 0"

    vmf.spawn["skyname"] = "sky_l4d_c4m4_hdr"
    for ent in vmf.entities:
        if ent["classname"] == "env_fog_controller":
            ent["fogcolor"] = "70 82 92"
            ent["fogcolor2"] = "70 82 92"
            ent["fogstart"] = "60"
            ent["fogend"] = "2400"
            ent["fogmaxdensity"] = "0.95"
        if ent["classname"] == "logic_auto":
            for out in ent.outputs:
                if out.input == "Set2DSkyboxFogFactor":
                    out.params = "1.0"

    # bbox
    mins = Vec(1e9, 1e9, 1e9)
    maxs = Vec(-1e9, -1e9, -1e9)
    for solid in list(vmf.brushes) + [s for e in vmf.entities for s in e.solids]:
        mn, mx = solid.get_bbox()
        for i in range(3):
            mins[i] = min(mins[i], mn[i])
            maxs[i] = max(maxs[i], mx[i])
    cx, cy = (mins.x + maxs.x) / 2, (mins.y + maxs.y) / 2
    sky_z = maxs.z - 420

    # 风：让雨丝有持续斜向和阵风变化
    vmf.create_ent(
        "env_wind", targetname="r88_wind",
        origin=f"{cx:.0f} {cy:.0f} {maxs.z - 200:.0f}",
        angles="0 -135 0", windradius="-1",
        minwind="30", maxwind="70", mingust="60", maxgust="130",
        gustduration="5", gustdirchange="30",
    )

    # 雨声：静默启动，由脚本按阶段播放/停止
    vmf.create_ent(
        "ambient_generic", targetname="r88_rain_loop",
        origin=f"{cx:.0f} {cy:.0f} {maxs.z - 200:.0f}",
        message="ambient/ambience/rainscapes/crucial_waterrain_hard_loop.wav",
        health="10", radius="6000", pitch="100", spawnflags="49", StartSilent="1",
    )

    # 雷声三级：远/中/近
    for tname, path in (
        ("storm_thunder_far", "ambient/weather/thunderstorm/thunder_far_away_2.wav"),
        ("storm_thunder_mid", "ambient/ambience/rainscapes/thunder_close03.wav"),
        ("storm_thunder_near", "ambient/ambience/rainscapes/thunder_close01.wav"),
    ):
        vmf.create_ent(
            "ambient_generic", targetname=tname,
            origin=f"{cx:.0f} {cy:.0f} {maxs.z - 200:.0f}",
            message=path, health="10", radius="10000", spawnflags="49", StartSilent="1",
        )

    # 真实闪电：官方 storm_lightning_02 + cpoint1 落地目标
    # 之前只放 info_particle_system 不出闪电，根因是缺 cpoint1；补上后实拍可见。
    bolt_specs = (
        ("storm_bolt_1", 6200, 4200),
        ("storm_bolt_2", cx, cy),
        ("storm_bolt_3", cx + 3500, cy),
        ("storm_bolt_4", cx - 3500, cy),
        ("storm_bolt_5", cx, cy + 3500),
        ("storm_bolt_6", cx, cy - 3500),
    )
    for idx, (tname, bx, by) in enumerate(bolt_specs, 1):
        target = f"storm_bolt_target_{idx}"
        vmf.create_ent(
            "info_particle_target", targetname=target,
            origin=f"{bx:.0f} {by:.0f} 100",
        )
        vmf.create_ent(
            "info_particle_system", targetname=tname,
            origin=f"{bx:.0f} {by:.0f} {maxs.z - 1200:.0f}",
            effect_name="storm_lightning_02", start_active="0",
            cpoint1=target, angles="0 0 0",
        )

    # 脚本用来停旧计时器的空定时器（兼容 coord2map 脚本的写法）
    vmf.create_ent(
        "logic_timer", targetname="storm_timer", RefireTime="1",
        spawnflags="1", StartDisabled="1",
        origin=f"{cx:.0f} {cy:.0f} {maxs.z - 100:.0f}",
    )

    # 逻辑脚本实体：加载 r88_weather.nut
    vmf.create_ent(
        "logic_script", targetname="r88_weather_script",
        vscripts="r88_weather", origin=f"{cx:.0f} {cy:.0f} {maxs.z - 100:.0f}",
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
    shutil.copy2(NUT, GAME / "scripts" / "vscripts" / "r88_weather.nut")

    ents = list(new.ents.entities)
    info = {
        "map": name, "bsp": tmp_bsp.stat().st_size, "entities": len(ents),
        "rain_alpha": next((e.get("renderamt") for e in ents
                            if e["classname"] == "func_precipitation"), None),
        "script": sum(1 for e in ents if e["classname"] == "logic_script"
                      and e.get("vscripts") == "r88_weather"),
        "bolts": sum(1 for e in ents if e.get("targetname", "").startswith("storm_bolt")
                     and e["classname"] == "info_particle_system"),
        "thunders": sum(1 for e in ents if e.get("targetname", "").startswith("storm_thunder")),
        "hdr": len(new.lumps[BSP_LUMPS.LIGHTING_HDR].data),
        "pvs": len(new.lumps[BSP_LUMPS.VISIBILITY].data),
    }
    (OUT / f"{name}.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()



