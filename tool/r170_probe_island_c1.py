# -*- coding: utf-8 -*-
"""R170：只读盘点 island_c1 出生点附近的实体、道具与可用落脚点。

不写地图，只回答三件事：
- 出生点坐标/朝向，以及脚下地面高度；
- 半径 500 内已有实体/静态道具，避免重复放同类物件；
- 候选模型 mail_box / gascan / fire extinguisher 的 hull，供下一步定位。
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from srctools.math import Angle, Vec
from srctools.bsp import BSP
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = ROOT / "maps" / "campaign" / "island_c1.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "island_c1.vmf"
OUT = ROOT / "reports" / "r170_island_c1_probe.json"
MODELS = (
    "models/props_junk/gascan001a.mdl",
    "models/props/cs_office/fire_extinguisher.mdl",
    "models/props_urban/mail_box001.mdl",
)


def main() -> None:
    """输出出生点、近邻实体和候选模型 hull。"""
    vmf = VMF.parse(str(VMF_PATH))
    spawns = [e for e in vmf.entities if e["classname"] == "info_player_start"]
    if not spawns:
        raise SystemExit("没有 info_player_start")
    spawn = spawns[0]
    origin = Vec.from_str(spawn["origin"])
    angles = Angle.from_str(spawn.get("angles", "0 0 0"))
    print("SPAWN", origin, angles)

    bsp = BSP(str(MAP))
    ents = list(bsp.ents.entities)
    near = []
    for e in ents:
        try:
            pos = Vec.from_str(e["origin"])
        except (KeyError, ValueError):
            continue
        dist = math.dist(tuple(pos), tuple(origin))
        if dist <= 500:
            near.append({
                "classname": e["classname"],
                "targetname": e.get("targetname", ""),
                "model": e.get("model", ""),
                "origin": e["origin"],
                "angles": e.get("angles", ""),
                "dist": round(dist, 1),
            })
    near.sort(key=lambda r: r["dist"])

    # 在出生点正前方和左右各 150 单位处向下采样地面最高 brush 顶面。
    ground = []
    yaw = math.radians(angles.yaw)
    forward = Vec(math.cos(yaw), math.sin(yaw), 0)
    right = Vec(-math.sin(yaw), math.cos(yaw), 0)
    for fx, rx in ((120, 0), (80, -70), (-40, -80), (60, 80)):
        p = origin + forward * fx + right * rx
        tops = []
        for brush in vmf.brushes:
            bb = brush.get_bbox()
            if bb[0][0] <= p.x <= bb[1][0] and bb[0][1] <= p.y <= bb[1][1]:
                tops.append(round(bb[1][2], 2))
        ground.append({"x": round(p.x, 1), "y": round(p.y, 1), "tops": sorted(set(tops), reverse=True)[:4]})

    model_info = {}
    for name in MODELS:
        try:
            md = bsp.model(name)
        except Exception as exc:  # noqa: BLE001 - 探测用，记录失败模型
            model_info[name] = {"error": str(exc)}
            continue
        model_info[name] = {
            "hull_min": [round(v, 2) for v in md.hull_min],
            "hull_max": [round(v, 2) for v in md.hull_max],
        }

    result = {
        "map": "island_c1",
        "spawn": {"origin": list(origin), "angles": [angles.pitch, angles.yaw, angles.roll]},
        "near_entities": near,
        "ground": ground,
        "models": model_info,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()




