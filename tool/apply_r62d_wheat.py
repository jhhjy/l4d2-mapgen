"""第62d轮：按新位置重算静态麦丛的可见叶子，压掉渲染预算告警。

62c 仍然报 `Scene too complex`。原因是复制出来的静态道具沿用了原麦丛
4 个可见叶子，等于在多个 PVS 里都“可见”，渲染器一帧要处理太多实例。
这里复制时改为只登记新位置所在的叶子；位置落不进任何叶子时才回退原集合。
"""
from __future__ import annotations

import math
import random
import shutil
from pathlib import Path

from srctools.bsp import BSP, StaticProp
from srctools.math import Angle, Vec

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
BACKUP = ROOT / "maps" / "r62b_bsp_backup"

MAPS = ["wheat_c1", "wheat_c2", "wheat_c3"]
SEEDS = {"wheat_c1": 6501, "wheat_c2": 6514, "wheat_c3": 6527}
KEEP_DIST = 1500.0


def leaves_at(bsp: BSP, x: float, y: float, z: float) -> set:
    """返回包住该点的所有叶子；叶子边界是闭区间。"""
    hits = {
        leaf for leaf in bsp.visleafs
        if leaf.mins.x <= x <= leaf.maxes.x
        and leaf.mins.y <= y <= leaf.maxes.y
        and leaf.mins.z <= z <= leaf.maxes.z
    }
    return hits


def clone_at(bsp: BSP, prop: StaticProp, dx: float, dy: float, dyaw: float) -> StaticProp:
    pos = Vec(prop.origin.x + dx, prop.origin.y + dy, prop.origin.z)
    vis = leaves_at(bsp, pos.x, pos.y, pos.z) or set(prop.visleafs)
    return StaticProp(
        prop.model,
        pos,
        Angle(prop.angles.pitch, prop.angles.yaw + dyaw, prop.angles.roll),
        prop.scaling,
        vis,
        prop.solidity,
        prop.flags,
        prop.skin,
        prop.min_fade,
        prop.max_fade,
        prop.lighting,
        prop.fade_scale,
        prop.min_dx_level,
        prop.max_dx_level,
        prop.min_cpu_level,
        prop.max_cpu_level,
        prop.min_gpu_level,
        prop.max_gpu_level,
        prop.tint,
        prop.renderfx,
        prop.disable_on_xbox,
        prop.lightmap_x,
        prop.lightmap_y,
    )


def main() -> None:
    for name in MAPS:
        src = CAMPAIGN / f"{name}.bsp"
        shutil.copy2(BACKUP / f"{name}.bsp", src)
        bsp = BSP(src)
        props = list(bsp.props)
        rng = random.Random(SEEDS[name])
        wheat = [p for p in props if "wheat_field" in p.model]

        out = list(props)
        fallback = 0
        for prop in wheat:
            ang = rng.uniform(0, math.tau)
            r = rng.uniform(140, 300)
            copy = clone_at(bsp, prop, math.cos(ang) * r, math.sin(ang) * r,
                            rng.uniform(-45, 45))
            if copy.visleafs == set(prop.visleafs):
                fallback += 1
            out.append(copy)
        bsp.props = out

        kept = removed = 0
        for ent in list(bsp.ents.entities):
            if not str(ent.get("targetname", "")).startswith("og_r62_wheat"):
                continue
            ox, oy, _ = map(float, ent["origin"].split())
            near = min(math.hypot(ox - p.origin.x, oy - p.origin.y) for p in wheat)
            if near < KEEP_DIST:
                bsp.ents.entities.remove(ent)
                removed += 1
            else:
                kept += 1
                if float(ent.get("uniformscale", 1)) > 2.2:
                    ent["uniformscale"] = "2.2"
        bsp.save()
        print(f"{name}: static wheat {len(wheat)*2} fallback {fallback}; "
              f"dynamic kept {kept} removed {removed}; props {len(out)}")


if __name__ == "__main__":
    main()
