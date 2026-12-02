"""第62b轮：把已有静态麦丛复制成更密的连片麦海。

思路：L4D2 的 prop_static 不支持逐实例缩放（静态道具版本 V9 没有 scale 字段），
但静态道具表可以直接复制条目。对每个麦丛再生成两份偏移副本：
  A 份 80~160 单位，补田块内部空隙；
  B 份 220~380 单位，把田块边缘向外推。
副本沿用原模型的朝向、光照、叶子集合，solidity=0 不参与碰撞，
所以不会挡路，只增加画面密度。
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
SEEDS = {"wheat_c1": 6301, "wheat_c2": 6314, "wheat_c3": 6327}


def clone(prop: StaticProp, dx: float, dy: float, dyaw: float) -> StaticProp:
    """复制一个静态道具，只改平面位置和朝向。"""
    return StaticProp(
        prop.model,
        Vec(prop.origin.x + dx, prop.origin.y + dy, prop.origin.z),
        Angle(prop.angles.pitch, prop.angles.yaw + dyaw, prop.angles.roll),
        prop.scaling,
        set(prop.visleafs),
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
    BACKUP.mkdir(parents=True, exist_ok=True)
    for name in MAPS:
        src = CAMPAIGN / f"{name}.bsp"
        bak = BACKUP / f"{name}.bsp"
        if not bak.exists():
            shutil.copy2(src, bak)
        bsp = BSP(src)
        props = list(bsp.props)
        rng = random.Random(SEEDS[name])
        out: list[StaticProp] = []
        added_near = added_far = 0
        for prop in props:
            out.append(prop)
            if "wheat_field" not in prop.model:
                continue
            # A 份：近距补缝
            ang = rng.uniform(0, math.tau)
            r = rng.uniform(80, 160)
            out.append(clone(prop, math.cos(ang) * r, math.sin(ang) * r,
                             rng.uniform(-35, 35)))
            added_near += 1
            # B 份：外扩推边
            ang = rng.uniform(0, math.tau)
            r = rng.uniform(220, 380)
            out.append(clone(prop, math.cos(ang) * r, math.sin(ang) * r,
                             rng.uniform(-65, 65)))
            added_far += 1
        bsp.props = out
        bsp.save()
        print(f"{name}: wheat {sum('wheat_field' in p.model for p in props)} "
              f"+near {added_near} +far {added_far} total {len(out)} "
              f"size {src.stat().st_size}")


if __name__ == "__main__":
    main()
