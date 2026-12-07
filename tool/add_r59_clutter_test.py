"""第59轮试验：给麦田外围加枯树/电线杆/废弃谷架/拖拉机/草垛等剪影。

只改 BSP 实体，不重编译；先做 c1 测试图，确认高度、朝向和遮挡后再进正式包。
"""

from __future__ import annotations

import shutil
from pathlib import Path

from srctools.bsp import BSP
from srctools.vmf import Entity

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "maps" / "wheat_c1.bsp"
DEST = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\wheat_clutter_test.bsp")
Z = 523.0

# (model, x, y, z, yaw, scale)
PROPS = [
    ("models/props_urban/telephone_pole001.mdl", 1800, 4300, Z, 8, 1.00),
    ("models/props_urban/telephone_pole001.mdl", 4720, 6540, Z, 172, 0.95),
    ("models/props_foliage/swamp_cypress_dry01.mdl", 2280, 4520, Z, 25, 1.05),
    ("models/props_foliage/swamp_cypress_dry01.mdl", 5000, 6420, Z, 300, 1.00),
    ("models/props_fairgrounds/barn_truss_01.mdl", 2150, 6040, Z, 2, 0.92),
    ("models/props_vehicles/tractor01.mdl", -6350, -3360, Z, 160, 0.95),
    ("models/props_foliage/old_tree01.mdl", -6020, -1980, Z, 240, 1.05),
    ("models/props/de_inferno/hay_bail_stack.mdl", -5350, -3880, Z, 100, 1.00),
    ("models/props/de_prodigy/tirestack3.mdl", 1180, -3350, Z, 20, 0.95),
]


def main() -> int:
    shutil.copy2(SRC, DEST)
    bsp = BSP(DEST)
    vmf = bsp.ents
    ids = [int(e["id"]) for e in vmf.entities if str(e.get("id", "")).isdigit()]
    base = max(ids) + 10 if ids else 9000
    for i, (model, x, y, z, yaw, scale) in enumerate(PROPS):
        vmf.entities.append(Entity(vmf, {
            "id": str(base + i),
            "classname": "prop_dynamic",
            "targetname": f"og_r59_clutter_wheat_c1_{i:03d}",
            "model": model,
            "origin": f"{x} {y} {z}",
            "angles": f"0 {yaw} 0",
            "modelscale": f"{scale:.2f}",
            "solid": "0",
            "skin": "0",
            "fademaxdist": "2600",
        }))
    bsp.save(str(DEST))
    nav = SRC.with_suffix(".nav")
    if nav.exists():
        shutil.copy2(nav, DEST.with_suffix(".nav"))
    print(f"test map {DEST.stat().st_size} B props={len(PROPS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
