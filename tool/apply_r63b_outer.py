"""第63b轮：谷仓外圈补麦 + c_nedge 前景补麦 + 去掉挡视线护栏。

在 63 的基础上做三点：
1. 谷仓北/西/东补麦不变，但把 F7 机位到红门的视线做成一条楔形空道，
   门能看见，麦子照样把谷仓包起来；
2. c_nedge 机位前 135 单位的 `og_r60_clutter_*_011` 护栏删掉，
   它是近黑横条，正好挡在镜头前；
3. c_nedge 镜头与麦田之间补一圈静态麦丛，填掉前景裸地。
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
SEEDS = {"wheat_c1": 6701, "wheat_c2": 6714, "wheat_c3": 6727}
MODELS = [
    "models/props_foliage/wheat_field_s01.mdl",
    "models/props_foliage/wheat_field_s01_v2.mdl",
    "models/props_foliage/wheat_field_s01_v3.mdl",
    "models/props_foliage/wheat_field_s01_v4.mdl",
]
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
    # F7 机位到红门的视线楔形空道
    if dist_seg(x, y, *CAM_A, *DOOR) < 135:
        return True
    if math.hypot(x - CAM_A[0], y - CAM_A[1]) < 300:
        return True
    for bx, by, r in BLOCKERS:
        if math.hypot(x - bx, y - by) < r:
            return True
    return False


def cnedge_blocked(x, y):
    return math.hypot(x - CAM_B[0], y - CAM_B[1]) < 270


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


def add(bsp, vmf, props, base_wheat, x, y, model_i, rng, tag):
    if base_wheat and min(math.hypot(x - p.origin.x, y - p.origin.y)
                          for p in base_wheat) < 105:
        return False
    vis = leaves_at(bsp, x, y, 523)
    if not vis:
        return False
    model = MODELS[model_i % len(MODELS)]
    yaw = rng.uniform(0, 360)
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
        # 回到 63 之前的状态，重新生成本轮全部改动
        shutil.copy2(BACKUP / f"{name}.bsp", bsp_path)
        shutil.copy2(vmf_path.with_suffix(".vmf.bak-r63"), vmf_path)

        bsp = BSP(bsp_path)
        props = list(bsp.props)
        vmf = bsp.ents
        rng = random.Random(SEEDS[name])
        base = [p for p in props if "wheat_field" in p.model]

        added = 0
        # 谷仓外圈
        cand = []
        cand += list(grid(600, 1500, 3600, 4300, 180, rng))
        cand += list(grid(1520, 1900, 2850, 3550, 170, rng))
        cand += list(grid(300, 520, 3000, 3450, 170, rng))
        cand += list(grid(1500, 1900, 2400, 2800, 180, rng))
        cand += list(grid(600, 1600, 4300, 4550, 200, rng))
        for i, (x, y) in enumerate(cand):
            if barn_blocked(x, y):
                continue
            added += add(bsp, vmf, props, base, x, y, i, rng, "og_r63b_barn")

        # c_nedge 前景
        cand2 = list(grid(2400, 3400, 3800, 4500, 170, rng, 45))
        for i, (x, y) in enumerate(cand2):
            if cnedge_blocked(x, y):
                continue
            added += add(bsp, vmf, props, base, x, y, i + 5, rng, "og_r63b_cnedge")

        # 删掉挡在 c_nedge 镜头前的护栏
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
        print(f"{name}: +{added} wheat, props {len(props)}, rail removed {removed}")


if __name__ == "__main__":
    main()
