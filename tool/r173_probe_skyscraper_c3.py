# -*- coding: utf-8 -*-
"""R173：盘点 skyscraper_c3 出生点、近邻实体与地面。

只读 VMF/BSP，输出出生点朝向、半径 600 内实体、五个前方候选点地面顶面，
以及圆形检修盖附近的已有道具，避免重复或压住关键物件。
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from srctools.bsp import BSP
from srctools.math import Angle, Vec
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = "skyscraper_c3"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
OUT = ROOT / "reports" / "r173_skyscraper_c3_probe.json"


def main() -> None:
    """输出出生点、近邻实体、地面与候选点。"""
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
    for e in bsp.ents.entities:
        try:
            pos = Vec.from_str(e["origin"])
        except (KeyError, ValueError):
            continue
        dist = math.dist(tuple(pos), tuple(origin))
        if dist <= 600:
            near.append({
                "classname": e["classname"],
                "targetname": e.get("targetname", ""),
                "model": e.get("model", ""),
                "origin": e["origin"],
                "angles": e.get("angles", ""),
                "dist": round(dist, 1),
            })
    near.sort(key=lambda r: r["dist"])

    ground = []
    yaw = math.radians(angles.yaw)
    forward = Vec(math.cos(yaw), math.sin(yaw), 0)
    right = Vec(-math.sin(yaw), math.cos(yaw), 0)
    for fx, rx in ((60, 0), (90, 0), (120, 0), (60, -80), (60, 80), (100, -100), (100, 100)):
        p = origin + forward * fx + right * rx
        tops = []
        mats = set()
        for brush in vmf.brushes:
            bb = brush.get_bbox()
            if bb[0][0] <= p.x <= bb[1][0] and bb[0][1] <= p.y <= bb[1][1]:
                tops.append(round(bb[1][2], 2))
        ground.append({"x": round(p.x, 1), "y": round(p.y, 1), "tops": sorted(set(tops), reverse=True)[:4]})

    result = {
        "map": MAP,
        "spawn": {"origin": list(origin), "angles": [angles.pitch, angles.yaw, angles.roll]},
        "near_entities": near,
        "ground": ground,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

