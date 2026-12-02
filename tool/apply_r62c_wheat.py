"""第62c轮：单份静态麦丛加密 + 只保留外圈动态麦海。

第62b轮每个麦丛复制两份后，控制台出现
`Scene too complex: Exceeded threaded render data budget`，
说明一帧里的可渲染道具太多。这里改成：
1. 每个静态麦丛只复制一份，偏移 140~300 单位，兼顾补缝和外扩；
2. 动态麦丛只保留离原麦田 1500 单位以外的外圈，近处补缝全部交给静态副本；
3. 外圈动态比例上限仍为 2.2，避免出现巨型麦柱。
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
SEEDS = {"wheat_c1": 6401, "wheat_c2": 6414, "wheat_c3": 6427}
KEEP_DIST = 1500.0


def clone(prop: StaticProp, dx: float, dy: float, dyaw: float) -> StaticProp:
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
    for name in MAPS:
        src = CAMPAIGN / f"{name}.bsp"
        bak = BACKUP / f"{name}.bsp"
        # 从 62b 复制前的备份重新开始，避免副本叠副本。
        shutil.copy2(bak, src)
        bsp = BSP(src)
        props = list(bsp.props)
        rng = random.Random(SEEDS[name])
        wheat = [p for p in props if "wheat_field" in p.model]

        out = list(props)
        for prop in wheat:
            ang = rng.uniform(0, math.tau)
            r = rng.uniform(140, 300)
            out.append(clone(prop, math.cos(ang) * r, math.sin(ang) * r,
                             rng.uniform(-45, 45)))
        bsp.props = out

        # 只保留离原麦田足够远的动态外圈。
        kept = []
        removed = 0
        for ent in list(bsp.ents.entities):
            tn = str(ent.get("targetname", ""))
            if not tn.startswith("og_r62_wheat"):
                continue
            ox, oy, _ = map(float, ent["origin"].split())
            near = min(math.hypot(ox - p.origin.x, oy - p.origin.y) for p in wheat)
            if near < KEEP_DIST:
                bsp.ents.entities.remove(ent)
                removed += 1
            else:
                kept.append(tn)
                if float(ent.get("uniformscale", 1)) > 2.2:
                    ent["uniformscale"] = "2.2"
        bsp.save()
        print(f"{name}: wheat {len(wheat)} -> {len(wheat)*2} static; "
              f"dynamic kept {len(kept)} removed {removed}; props {len(out)}")


if __name__ == "__main__":
    main()
