# -*- coding: utf-8 -*-
"""R88 天气状态机：官方 type6 暴雨 + 冷灰风暴天空 + 随机雨时长 + 雷电视听。

设计（纯实体 I/O，不依赖 VScript）：
1. logic_auto 开局 1s 后随机选 4/8/12/16s 的初始等待；
2. relay_start 把 rain alpha 从 60->100->150->200->250 渐强，并开启雷电定时器；
3. 随机选 45/75/105s 的持续时长，到点 relay_end 渐弱到 0；
4. 随机选 20/35/50/65s 的停雨间隔，再回到 relay_start；
5. 雷电定时器每 9s 触发一次，随机选天空闪电位置 + 对应雷声；
6. 雨停时停雷电定时器和雨声，保证“雨停雷也停”。

天空盒、雾、风沿用本轮已经验证过的冷灰风暴参数。
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS
from srctools.math import Vec
from srctools.vmf import Output

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = GAME.parent / "bin" / "vbsp.exe"
OUT = ROOT / "reports" / "compile_test" / "r88_weather_logic"


def add_out(ent, out: str, targ: str, inp: str, param: str = "", delay: float = 0.0) -> None:
    ent.outputs.append(Output(out, targ, inp, param, delay))


def main() -> None:
    name = "wheat_c2"
    vmf_path = ROOT / "maps" / "campaign" / f"{name}.vmf"
    bsp_path = ROOT / "maps" / "campaign" / f"{name}.bsp"
    vmf = VMF.parse(vmf_path)

    # ---- 清掉旧 R88 天气逻辑，保证可重复执行 ----
    for ent in list(vmf.entities):
        t = ent.get("targetname", "")
        if t.startswith("r88_") or t.startswith("case_r88_") or t.startswith("timer_r88_"):
            vmf.entities.remove(ent)
        if ent["classname"] == "env_screenoverlay":
            vmf.entities.remove(ent)
    for ent in vmf.entities:
        if ent["classname"] == "logic_auto":
            for out in list(ent.outputs):
                if out.output == "StartOverlays" or out.target == "rain_screen":
                    ent.outputs.remove(out)

    # ---- 雨实体：官方 type6；初始 alpha 由状态机拉起 ----
    rain = next((e for e in vmf.entities if e["classname"] == "func_precipitation"), None)
    if rain is None:
        raise RuntimeError("no func_precipitation")
    rain["targetname"] = "rain"
    rain["preciptype"] = "6"
    rain["rendercolor"] = "105 120 135"
    rain["renderamt"] = "0"
    rain["minSpeed"] = "30"
    rain["maxSpeed"] = "50"
    rain["origin"] = "0 0 0"

    # ---- 风暴天空 + 冷灰雾 ----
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

    # ---- 地图包围盒，用于闪电和音源定位 ----
    mins = Vec(1e9, 1e9, 1e9)
    maxs = Vec(-1e9, -1e9, -1e9)
    for solid in list(vmf.brushes) + [s for e in vmf.entities for s in e.solids]:
        mn, mx = solid.get_bbox()
        for i in range(3):
            mins[i] = min(mins[i], mn[i])
            maxs[i] = max(maxs[i], mx[i])
    cx, cy = (mins.x + maxs.x) / 2, (mins.y + maxs.y) / 2
    sky_z = maxs.z - 420

    # ---- 雨声：复用已有 rain_ambience，静默启动，由状态机播放/停止 ----
    rain_snd = next((e for e in vmf.entities
                     if e["classname"] == "ambient_generic"
                     and "waterrain" in e.get("message", "")), None)
    if rain_snd is None:
        rain_snd = vmf.create_ent(
            "ambient_generic", targetname="r88_rain_loop",
            origin=f"{cx:.0f} {cy:.0f} {maxs.z - 200:.0f}",
            message="ambient/ambience/rainscapes/crucial_waterrain_hard_loop.wav",
            health="10", radius="6000", pitch="100",
        )
    else:
        rain_snd["targetname"] = "r88_rain_loop"
    rain_snd["spawnflags"] = "49"
    rain_snd["health"] = "10"
    rain_snd["radius"] = "6000"
    rain_snd["StartSilent"] = "1"

    # ---- 雷声：4 个一次性音源，随机选用 ----
    thunder_paths = [
        "ambient/ambience/rainscapes/thunder_close01.wav",
        "ambient/ambience/rainscapes/thunder_close03.wav",
        "ambient/weather/thunderstorm/thunder_1.wav",
        "ambient/weather/thunderstorm/thunder_far_away_2.wav",
    ]
    thunders = []
    for i, path in enumerate(thunder_paths, 1):
        th = vmf.create_ent(
            "ambient_generic", targetname=f"r88_thunder_{i}",
            origin=f"{cx:.0f} {cy:.0f} {maxs.z - 200:.0f}",
            message=path, health="10", radius="10000", spawnflags="49",
        )
        thunders.append(th)

    # ---- 雷击闪光：用短促 tonemap 曝光脉冲，不用屏幕 overlay，也不做整屏白闪 ----
    # tonemap_global 由地图已有 logic_auto 初始化，这里只做 0.3s 的轻微提亮。

    # ---- 地面轻震：雷击时给一点低频震感 ----
    shake = vmf.create_ent(
        "env_shake", targetname="r88_shake", origin=f"{cx:.0f} {cy:.0f} {maxs.z - 300:.0f}",
        radius="800", amplitude="2", frequency="35", duration="0.45",
    )

    # ---- 定时器：初始等待 / 降雨持续 / 停雨间隔 / 雷电间隔 ----
    def timer(tname: str, refire: str) -> None:
        vmf.create_ent(
            "logic_timer", targetname=tname, RefireTime=refire,
            spawnflags="1", StartDisabled="1",
            origin=f"{cx:.0f} {cy:.0f} {maxs.z - 100:.0f}",
        )

    for t, sec in (("04", "4"), ("06", "6"), ("08", "8"), ("10", "10")):
        timer(f"r88_timer_init_{t}", sec)
    for t, sec in (("20", "20"), ("35", "35"), ("50", "50"), ("65", "65")):
        timer(f"r88_timer_pause_{t}", sec)
    for t, sec in (("45", "45"), ("75", "75"), ("105", "105")):
        timer(f"r88_timer_dur_{t}", sec)
    timer("r88_timer_lightning", "9")

    # ---- 继电器 ----
    relay_init = vmf.create_ent("logic_relay", targetname="r88_relay_init")
    relay_start = vmf.create_ent("logic_relay", targetname="r88_relay_start")
    relay_end = vmf.create_ent("logic_relay", targetname="r88_relay_end")
    relay_lightning = vmf.create_ent("logic_relay", targetname="r88_relay_lightning")

    # ---- 随机选择器 ----
    case_init = vmf.create_ent("logic_case", targetname="r88_case_init")
    case_pause = vmf.create_ent("logic_case", targetname="r88_case_pause")
    case_dur = vmf.create_ent("logic_case", targetname="r88_case_dur")
    case_light = vmf.create_ent("logic_case", targetname="r88_case_light")

    # 开局随机等待：4/8/12/16 秒
    for idx, t in enumerate(("04", "06", "08", "10"), 1):
        add_out(case_init, f"OnCase{idx:02d}", f"r88_timer_init_{t}", "Enable")
    # 停雨随机间隔：20/35/50/65 秒
    for idx, t in enumerate(("20", "35", "50", "65"), 1):
        add_out(case_pause, f"OnCase{idx:02d}", f"r88_timer_pause_{t}", "Enable")
    # 降雨随机持续：45/75/105 秒
    for idx, t in enumerate(("45", "75", "105"), 1):
        add_out(case_dur, f"OnCase{idx:02d}", f"r88_timer_dur_{t}", "Enable")
    # 闪电：每个 case 播一个雷声（闪光统一由 relay_lightning 触发，保证闪/雷同数）
    bolt_thunder = [(1, 1), (2, 2), (3, 3), (4, 4), (5, 1), (6, 3)]
    for idx, (_b, th) in enumerate(bolt_thunder, 1):
        add_out(case_light, f"OnCase{idx:02d}", f"r88_thunder_{th}", "PlaySound")

    # ---- 定时器回调 ----
    for t in ("04", "06", "08", "10"):
        add_out(next(e for e in vmf.entities if e.get("targetname") == f"r88_timer_init_{t}"),
                "OnTimer", "r88_relay_start", "Trigger")
        add_out(next(e for e in vmf.entities if e.get("targetname") == f"r88_timer_init_{t}"),
                "OnTimer", "!self", "Disable")
    for t in ("20", "35", "50", "65"):
        add_out(next(e for e in vmf.entities if e.get("targetname") == f"r88_timer_pause_{t}"),
                "OnTimer", "r88_relay_start", "Trigger")
        add_out(next(e for e in vmf.entities if e.get("targetname") == f"r88_timer_pause_{t}"),
                "OnTimer", "!self", "Disable")
    for t in ("45", "75", "105"):
        add_out(next(e for e in vmf.entities if e.get("targetname") == f"r88_timer_dur_{t}"),
                "OnTimer", "r88_relay_end", "Trigger")
        add_out(next(e for e in vmf.entities if e.get("targetname") == f"r88_timer_dur_{t}"),
                "OnTimer", "!self", "Disable")
    add_out(next(e for e in vmf.entities if e.get("targetname") == "r88_timer_lightning"),
            "OnTimer", "r88_relay_lightning", "Trigger")

    # 开局：1 秒后随机等待
    add_out(relay_init, "OnTrigger", "r88_case_init", "PickRandom")
    add_out(relay_init, "OnTrigger", "rain", "alpha", "0")
    add_out(relay_init, "OnTrigger", "r88_rain_loop", "StopSound")

    # 开始下雨：渐强 + 雨声 + 雷电 + 随机时长
    for i, alpha in enumerate((60, 90, 120, 150, 180)):
        add_out(relay_start, "OnTrigger", "rain", "alpha", str(alpha), i)
    add_out(relay_start, "OnTrigger", "r88_rain_loop", "PlaySound")
    add_out(relay_start, "OnTrigger", "r88_timer_lightning", "Enable")
    add_out(relay_start, "OnTrigger", "r88_case_dur", "PickRandom")

    # 停雨：渐弱 + 停雨声 + 停雷电 + 随机间隔
    for i, alpha in enumerate((180, 150, 120, 75, 0)):
        add_out(relay_end, "OnTrigger", "rain", "alpha", str(alpha), i)
    add_out(relay_end, "OnTrigger", "r88_rain_loop", "StopSound", "", 5.0)
    add_out(relay_end, "OnTrigger", "r88_timer_lightning", "Disable")
    for t in ("45", "75", "105"):
        add_out(relay_end, "OnTrigger", f"r88_timer_dur_{t}", "Disable")
    add_out(relay_end, "OnTrigger", "r88_case_pause", "PickRandom", "", 5.0)

    # 闪电：随机雷声 + 0.3s 轻微曝光脉冲 + 轻震，雨停时定时器关闭
    add_out(relay_lightning, "OnTrigger", "r88_case_light", "PickRandomShuffle")
    add_out(relay_lightning, "OnTrigger", "r88_shake", "StartShake")
    add_out(relay_lightning, "OnTrigger", "tonemap_global", "SetAutoExposureMin", "1.2")
    add_out(relay_lightning, "OnTrigger", "tonemap_global", "SetAutoExposureMax", "2.8")
    add_out(relay_lightning, "OnTrigger", "tonemap_global", "SetTonemapRate", "120")
    add_out(relay_lightning, "OnTrigger", "tonemap_global", "SetAutoExposureMin", "0.85", 0.30)
    add_out(relay_lightning, "OnTrigger", "tonemap_global", "SetAutoExposureMax", "2.35", 0.30)
    add_out(relay_lightning, "OnTrigger", "tonemap_global", "SetTonemapRate", "0.20", 0.70)

    # 开场自动：立即触发随机等待选择器，避免 logic_auto 延时输出不执行
    auto = vmf.create_ent("logic_auto", targetname="r88_weather_auto")
    add_out(auto, "OnMapSpawn", "r88_relay_init", "Trigger")

    # ---- full vbsp，保留旧 HDR/PVS/PAKFILE ----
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

    ents = list(new.ents.entities)
    info = {
        "map": name, "bsp": tmp_bsp.stat().st_size, "entities": len(ents),
        "rain_alpha": next((e.get("renderamt") for e in ents
                            if e["classname"] == "func_precipitation"), None),
        "logic_relays": sum(1 for e in ents if e["classname"] == "logic_relay"),
        "logic_timers": sum(1 for e in ents if e["classname"] == "logic_timer"),
        "logic_cases": sum(1 for e in ents if e["classname"] == "logic_case"),
        "tonemap": sum(1 for e in ents if e["classname"] == "env_tonemap_controller"),
        "hdr": len(new.lumps[BSP_LUMPS.LIGHTING_HDR].data),
        "pvs": len(new.lumps[BSP_LUMPS.VISIBILITY].data),
    }
    (OUT / f"{name}.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
