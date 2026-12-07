"""第59轮综合测试：白昼天空 + 近雾 + 麦色去暖 + 外围荒废剪影。

生成到游戏 maps 下的 wheat_r59_test.bsp，只改实体键值，不动 lightmap。
"""

from __future__ import annotations

import shutil
from pathlib import Path

from srctools.bsp import BSP
from srctools.vmf import Entity

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "maps" / "wheat_c1.bsp"
DEST = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\wheat_r59_test.bsp")
Z = 523.0
PROPS = [
    ("models/props_urban/telephone_pole001.mdl", 1650, 4280, Z, 8, 1.00),
    ("models/props_urban/telephone_pole001.mdl", 4820, 6300, Z, 172, 0.95),
    ("models/props_urban/telephone_pole001.mdl", -6080, -3480, Z, 92, 0.98),
    ("models/props_foliage/old_tree01.mdl", 2280, 4680, Z, 25, 1.10),
    ("models/props_foliage/old_tree01.mdl", 4920, 4560, Z, 300, 1.05),
    ("models/props_foliage/old_tree01.mdl", -6100, -2350, Z, 120, 1.08),
    ("models/props_foliage/swamp_cypress_dry01.mdl", 2320, 6200, Z, 60, 1.00),
    ("models/props_fairgrounds/barn_truss_01.mdl", 2150, 5850, Z, 2, 0.92),
    ("models/props_vehicles/tractor01.mdl", 1980, 5950, Z, 160, 0.95),
    ("models/props_de_prodigy/tirestack3.mdl", 1180, -3350, Z, 20, 0.95),
    ("models/props/de_inferno/hay_bail_stack.mdl", -5350, -3880, Z, 100, 1.00),
]


def main() -> int:
    shutil.copy2(SRC, DEST)
    bsp = BSP(DEST)
    bsp.ents.spawn["skyname"] = "sky_l4d_c1_1_hdr"
    for e in bsp.ents.entities:
        if e["classname"] == "env_fog_controller":
            e["fogcolor"] = "205 190 164"
            e["fogcolor2"] = "205 190 164"
            e["fogstart"] = "1800"
            e["fogend"] = "8000"
            e["fogmaxdensity"] = "0.85"
    ids = [int(e["id"]) for e in bsp.ents.entities if str(e.get("id", "")).isdigit()]
    base = max(ids) + 10 if ids else 9000
    for i, (model, x, y, z, yaw, scale) in enumerate(PROPS):
        bsp.ents.entities.append(Entity(bsp.ents, {
            "id": str(base + i),
            "classname": "prop_dynamic",
            "targetname": f"og_r59_clutter_wheat_c1_{i:03d}",
            "model": model,
            "origin": f"{x} {y} {z}",
            "angles": f"0 {yaw} 0",
            "modelscale": f"{scale:.2f}",
            "solid": "0",
            "skin": "0",
            "fademaxdist": "2800",
        }))
    bsp.save(str(DEST))
    nav = SRC.with_suffix(".nav")
    if nav.exists():
        shutil.copy2(nav, DEST.with_suffix(".nav"))
    print(f"test map {DEST.stat().st_size} B props={len(PROPS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
