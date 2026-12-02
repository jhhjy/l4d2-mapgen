# -*- coding: utf-8 -*-
"""R171：只读盘点 skyscraper_c1 出生点附近实体、地面与已有消防栓。

不写地图；输出出生点朝向、半径 500 内近邻、四个前方候选点的地面顶面，
以及现有 hydrant 实体，避免重复或压住木箱/路锥/垃圾桶。
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from srctools.bsp import BSP
from srctools.math import Angle, Vec
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c1.vmf"
OUT = ROOT / "reports" / "r171_skyscraper_c1_probe.json"


def main() -> None:
    """输出出生点、近邻、地面与现有消防栓。"""
    vmf = VMF.parse(str(VMF_PATH))
    spawns = [e for e in vmf.entities if e.get("classname") == "info_player_start"]
    if not spawns:
        raise SystemExit("没有 info_player_start")
    spawn = spawns[0]
    origin = Vec.from_str(spawn["origin"])
    angles = Angle.from_str(spawn.get("angles", "0 0 0"))
    print("SPAWN", origin, angles)

    bsp = BSP(str(BSP_PATH))
    near = []
    hydrants = []
    for e in bsp.ents.entities:
        model = e.get("model", "")
        if "hydrant" in model.lower():
            hydrants.append({"targetname": e.get("targetname", ""), "model": model, "origin": e.get("origin", "")})
        try:
            pos = Vec.from_str(e["origin"])
        except (KeyError, ValueError):
            continue
        dist = math.dist(tuple(pos), tuple(origin))
        if dist <= 500:
            near.append({
                "classname": e["classname"],
                "targetname": e.get("targetname", ""),
                "model": model,
                "origin": e["origin"],
                "dist": round(dist, 1),
            })
    near.sort(key=lambda r: r["dist"])

    ground = []
    yaw = math.radians(angles.yaw)
    forward = Vec(math.cos(yaw), math.sin(yaw), 0)
    right = Vec(-math.sin(yaw), math.cos(yaw), 0)
    for fx, rx in ((120, 0), (80, -80), (80, 80), (180, -120), (180, 120)):
        p = origin + forward * fx + right * rx
        tops = []
        for brush in vmf.brushes:
            bb = brush.get_bbox()
            if bb[0][0] <= p.x <= bb[1][0] and bb[0][1] <= p.y <= bb[1][1]:
                tops.append(round(bb[1][2], 2))
        ground.append({"x": round(p.x, 1), "y": round(p.y, 1), "tops": sorted(set(tops), reverse=True)[:4]})

    result = {
        "map": "skyscraper_c1",
        "spawn": {"origin": list(origin), "angles": [angles.pitch, angles.yaw, angles.roll]},
        "near_entities": near,
        "ground": ground,
        "hydrants": hydrants,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
