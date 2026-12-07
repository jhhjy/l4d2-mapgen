"""第63轮：把谷仓院子外圈补成麦田，让 a_road 不再是一块秃院子。

谷仓固定在三章同一坐标（x 634~1410, y 2929~3465）。第62轮为了不挡门、
不压筒仓和草垛，把这一圈留空了。这里只在院子外圈补静态麦丛：
- 谷仓北侧：接到北边大麦田；
- 谷仓东侧：留出到红门的走道，其余铺满；
- 谷仓西侧、南侧：少量补缝；
- 不同时压草垛、筒仓、岩石，也不把 F7 机位包住。

补的是静态道具，不增加动态实体；每株按新位置登记可见叶子。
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
SEEDS = {"wheat_c1": 6601, "wheat_c2": 6614, "wheat_c3": 6627}
MODELS = [
    "models/props_foliage/wheat_field_s01.mdl",
    "models/props_foliage/wheat_field_s01_v2.mdl",
    "models/props_foliage/wheat_field_s01_v3.mdl",
    "models/props_foliage/wheat_field_s01_v4.mdl",
]
# 谷仓本体（含门框），四周留 120 单位。
BARN = (634, 2929, 1410, 3465)
DOOR_LANE = (1400, 3040, 1640, 3360)   # 红门前的走道，保持空
CAMERA = (2000.0, 2600.0, 300.0)        # F7 a_road 机位，避免被包住
BLOCKERS = [(501.8, 2936.8, 130), (1631.8, 3436.8, 130),
            (696, 2763, 110), (544, 3372, 110),
            (1087, 2713, 110), (1146, 2775, 110),
            (1670, 3481, 130)]


def in_box(x: float, y: float, box: tuple[float, float, float, float]) -> bool:
    return box[0] <= x <= box[2] and box[1] <= y <= box[3]


def blocked(x: float, y: float) -> bool:
    if in_box(x, y, (BARN[0] - 120, BARN[1] - 120, BARN[2] + 120, BARN[3] + 120)):
        return True
    if in_box(x, y, DOOR_LANE):
        return True
    if math.hypot(x - CAMERA[0], y - CAMERA[1]) < CAMERA[2]:
        return True
    for bx, by, r in BLOCKERS:
        if math.hypot(x - bx, y - by) < r:
            return True
    return False


def leaves_at(bsp: BSP, x: float, y: float, z: float) -> set:
    return {
        leaf for leaf in bsp.visleafs
        if leaf.mins.x <= x <= leaf.maxes.x
        and leaf.mins.y <= y <= leaf.maxes.y
        and leaf.mins.z <= z <= leaf.maxes.z
    }


def grid(x0, x1, y0, y1, step, rng):
    for y in range(y0, y1 + 1, step):
        for x in range(x0, x1 + 1, step):
            yield (x + rng.uniform(-55, 55), y + rng.uniform(-55, 55))


def main() -> None:
    BACKUP.mkdir(parents=True, exist_ok=True)
    for name in MAPS:
        bsp_path = CAMPAIGN / f"{name}.bsp"
        vmf_path = CAMPAIGN / f"{name}.vmf"
        shutil.copy2(bsp_path, BACKUP / f"{name}.bsp")
        shutil.copy2(vmf_path, vmf_path.with_suffix(".vmf.bak-r63"))

        bsp = BSP(bsp_path)
        props = list(bsp.props)
        vmf = bsp.ents
        rng = random.Random(SEEDS[name])
        base_wheat = [p for p in props if "wheat_field" in p.model]

        candidates = []
        # 北侧：谷仓背后接到北边大麦田
        candidates += list(grid(600, 1500, 3600, 4300, 180, rng))
        # 东侧：红门走道以东
        candidates += list(grid(1520, 1900, 2850, 3550, 170, rng))
        # 西侧窄带
        candidates += list(grid(300, 520, 3000, 3450, 170, rng))
        # 南侧前景，避开 F7 机位
        candidates += list(grid(1500, 1900, 2400, 2800, 180, rng))
        # 最北再接一段，接到 y>=4500 的既有麦田
        candidates += list(grid(600, 1600, 4300, 4550, 200, rng))

        added = 0
        for i, (x, y) in enumerate(candidates):
            if blocked(x, y):
                continue
            # 离已有麦丛太近就不叠，避免局部过密
            if base_wheat and min(math.hypot(x - p.origin.x, y - p.origin.y)
                                  for p in base_wheat) < 110:
                continue
            model = MODELS[i % len(MODELS)]
            vis = leaves_at(bsp, x, y, 523)
            if not vis:
                continue
            props.append(StaticProp(
                model, Vec(x, y, 523), Angle(0, rng.uniform(0, 360), 0),
                Vec(1, 1, 1), vis, 0, StaticPropFlags.NO_SHADOW, 0, 0.0, 0.0,
                Vec(255, 255, 255), 1.0, 0, 0, 0, 0, 0, 0,
                Vec(255, 255, 255), 255, False, 32, 32,
            ))
            # 同步进 VMF，保证以后重编不丢
            vmf.entities.append(Entity(vmf, {
                "classname": "prop_static",
                "origin": f"{x:.3f} {y:.3f} 523",
                "angles": f"0 {rng.uniform(0, 360):.3f} 0",
                "model": model,
                "solid": "0",
                "disableshadows": "1",
                "fademaxdist": "8000",
                "skin": "0",
            }))
            added += 1

        bsp.props = props
        bsp.save()
        vmf.export(inc_version=False)
        print(f"{name}: added {added} barn wheat, props {len(props)}, "
              f"ents {len(vmf.entities)}")


if __name__ == "__main__":
    main()
