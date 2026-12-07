"""第63c轮：c_nedge 前景改用低矮杂草，不再铺高麦墙。

63b 在 c_nedge 镜头 270 单位外直接铺麦，结果镜头被麦墙包住，看不到地平线。
这轮改成：
- 谷仓外圈补麦和红门视线楔形空道保留；
- c_nedge 删掉挡路护栏；
- 镜头 260~680 单位只放低矮 `weed_clump01`，形成田边草带；
- 高麦仍从原有田块边界开始，不往镜头前压。
"""
from __future__ import annotations

import math
import random
import shutil
from pathlib import Path

from srctools.bsp import BSP, StaticProp, StaticPropFlags
from srctools.math import Angle, Vec
from srctools.vmf import Entity

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
BACKUP = ROOT / "maps" / "r63_bsp_backup"

MAPS = ["wheat_c1", "wheat_c2", "wheat_c3"]
SEEDS = {"wheat_c1": 6801, "wheat_c2": 6814, "wheat_c3": 6827}
MODELS = [
    "models/props_foliage/wheat_field_s01.mdl",
    "models/props_foliage/wheat_field_s01_v2.mdl",
    "models/props_foliage/wheat_field_s01_v3.mdl",
    "models/props_foliage/wheat_field_s01_v4.mdl",
]
WEED = "models/props_foliage/weed_clump01.mdl"
BARN = (634, 2929, 1410, 3465)
CAM_A = (2000.0, 2600.0)
DOOR = (1410.0, 3200.0)
CAM_B = (2872.0, 4100.0)
BLOCKERS = [(501.8, 2936.8, 130), (1631.8, 3436.8, 130),
            (696, 2763, 110), (544, 3372, 110),
            (1087, 2713, 110), (1146, 2775, 110),
            (1670, 3481, 130)]


def dist_seg(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    t = max(0.0, min(1.0, (wx * vx + wy * vy) / (vx * vx + vy * vy)))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))


def in_box(x, y, box):
    return box[0] <= x <= box[2] and box[1] <= y <= box[3]


def barn_blocked(x, y):
    if in_box(x, y, (BARN[0] - 120, BARN[1] - 120, BARN[2] + 120, BARN[3] + 120)):
        return True
    if dist_seg(x, y, *CAM_A, *DOOR) < 135:
        return True
    if math.hypot(x - CAM_A[0], y - CAM_A[1]) < 300:
        return True
    for bx, by, r in BLOCKERS:
        if math.hypot(x - bx, y - by) < r:
            return True
    return False


def leaves_at(bsp, x, y, z):
    return {
        leaf for leaf in bsp.visleafs
        if leaf.mins.x <= x <= leaf.maxes.x
        and leaf.mins.y <= y <= leaf.maxes.y
        and leaf.mins.z <= z <= leaf.maxes.z
    }


def grid(x0, x1, y0, y1, step, rng, jitter=55):
    for y in range(y0, y1 + 1, step):
        for x in range(x0, x1 + 1, step):
            yield (x + rng.uniform(-jitter, jitter), y + rng.uniform(-jitter, jitter))


def add(bsp, vmf, props, base, x, y, model, yaw, tag, min_gap=105):
    if base and min_gap and min(math.hypot(x - p.origin.x, y - p.origin.y)
                               for p in base) < min_gap:
        return False
    vis = leaves_at(bsp, x, y, 523)
    if not vis:
        return False
    props.append(StaticProp(
        model, Vec(x, y, 523), Angle(0, yaw, 0), Vec(1, 1, 1), vis,
        0, StaticPropFlags.NO_SHADOW, 0, 0.0, 0.0, Vec(255, 255, 255), 1.0,
        0, 0, 0, 0, 0, 0, Vec(255, 255, 255), 255, False, 32, 32,
    ))
    vmf.entities.append(Entity(vmf, {
        "classname": "prop_static",
        "targetname": tag,
        "origin": f"{x:.3f} {y:.3f} 523",
        "angles": f"0 {yaw:.3f} 0",
        "model": model,
        "solid": "0",
        "disableshadows": "1",
        "fademaxdist": "8000",
        "skin": "0",
    }))
    return True


def main():
    for name in MAPS:
        bsp_path = CAMPAIGN / f"{name}.bsp"
        vmf_path = CAMPAIGN / f"{name}.vmf"
        shutil.copy2(BACKUP / f"{name}.bsp", bsp_path)
        shutil.copy2(vmf_path.with_suffix(".vmf.bak-r63"), vmf_path)

        bsp = BSP(bsp_path)
        props = list(bsp.props)
        vmf = bsp.ents
        rng = random.Random(SEEDS[name])
        base = [p for p in props if "wheat_field" in p.model]

        added = 0
        cand = []
        cand += list(grid(600, 1500, 3600, 4300, 180, rng))
        cand += list(grid(1520, 1900, 2850, 3550, 170, rng))
        cand += list(grid(300, 520, 3000, 3450, 170, rng))
        cand += list(grid(1500, 1900, 2400, 2800, 180, rng))
        cand += list(grid(600, 1600, 4300, 4550, 200, rng))
        for i, (x, y) in enumerate(cand):
            if barn_blocked(x, y):
                continue
            added += add(bsp, vmf, props, base, x, y, MODELS[i % 4],
                         rng.uniform(0, 360), "og_r63c_barn")

        # c_nedge 低矮草带：三层环，避开镜头 260 以内
        weeds = 0
        for radius in (320, 430, 540, 650):
            for k in range(14):
                ang = math.tau * k / 14 + rng.uniform(-0.12, 0.12)
                x = CAM_B[0] + math.cos(ang) * radius
                y = CAM_B[1] + math.sin(ang) * radius
                if leaves_at(bsp, x, y, 523):
                    props.append(StaticProp(
                        WEED, Vec(x, y, 523), Angle(0, rng.uniform(0, 360), 0),
                        Vec(1, 1, 1), leaves_at(bsp, x, y, 523), 0,
                        StaticPropFlags.NO_SHADOW, 0, 0.0, 0.0,
                        Vec(255, 255, 255), 1.0, 0, 0, 0, 0, 0, 0,
                        Vec(255, 255, 255), 255, False, 32, 32,
                    ))
                    vmf.entities.append(Entity(vmf, {
                        "classname": "prop_static",
                        "targetname": "og_r63c_cnedge_weed",
                        "origin": f"{x:.3f} {y:.3f} 523",
                        "angles": f"0 {rng.uniform(0, 360):.3f} 0",
                        "model": WEED,
                        "solid": "0",
                        "disableshadows": "1",
                        "fademaxdist": "8000",
                        "skin": "0",
                    }))
                    weeds += 1

        removed = 0
        for ent in list(vmf.entities):
            tn = str(ent.get("targetname", ""))
            if "guardrail" in str(ent.get("model", "")) and tn.startswith("og_r60_clutter"):
                try:
                    ox, oy, _ = map(float, ent["origin"].split())
                except Exception:
                    continue
                if math.hypot(ox - CAM_B[0], oy - CAM_B[1]) < 400:
                    vmf.entities.remove(ent)
                    removed += 1

        bsp.props = props
        bsp.save()
        vmf.export(inc_version=False)
        print(f"{name}: barn +{added}, weeds {weeds}, rail {removed}, props {len(props)}")


if __name__ == "__main__":
    main()
