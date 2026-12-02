# -*- coding: utf-8 -*-
"""第三十二批 v3：只把 c1 白椅移到花坛南侧空地。

v2 实拍：c1 椅子仍在花坛内侧，脚踩在花坛里，作废。
v3 移到花坛南侧约 188、木箱西北约 140，机位改从南侧拍。
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from plan_round7 import BSP, find_floor, model_hull  # noqa: E402

PLAN = ROOT / "reports" / "all_maps_detail_plan_round32_20261123.json"
BSP_PATH = ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"
TARGET = {
    "target": "c1_detail_cafechair",
    "model": "models/props_urban/plastic_chair001.mdl",
    "x": -2480.0,
    "y": -2120.0,
    "yaw": 90,
    "camera": {"pos": "-2480 -2300 650", "pitch": 18, "yaw": 90},
    "camera2": {"pos": "-2480 -2220 630", "pitch": 16, "yaw": 90},
    "note": "花坛南侧约188、木箱西北约140，补一把白塑料椅并朝向花坛；v3 移出花坛，改从南侧拍，椅子不再踩进花坛土里。",
}


def main() -> int:
    v2 = PLAN.with_suffix(".json.v2")
    if not v2.exists():
        shutil.copyfile(PLAN, v2)

    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    bsp = BSP(BSP_PATH)
    ref_z = plan["maps"]["skyscraper_c1"]["add"][0]["z"]
    floor = find_floor(bsp, TARGET["x"], TARGET["y"], ref_z + 900, ref_z - 60)
    if floor is None:
        raise RuntimeError("c1 v3 找不到地面")
    hmin, _hmax = model_hull(TARGET["model"])
    z_model = floor[0] - hmin[2] + 0.5
    plan["maps"]["skyscraper_c1"]["camera"] = TARGET["camera"]
    plan["maps"]["skyscraper_c1"]["camera2"] = TARGET["camera2"]
    plan["maps"]["skyscraper_c1"]["add"][0].update({
        "target": TARGET["target"],
        "model": TARGET["model"],
        "x": TARGET["x"],
        "y": TARGET["y"],
        "z": round(z_model, 6),
        "yaw": TARGET["yaw"],
        "note": TARGET["note"],
    })
    plan["notes"] = "只改 ENTITIES lump，不重编译；四件均为 prop_dynamic_override / solid=0 / 纯视觉。v3 c1 已移出花坛，其余沿用 v2。"
    PLAN.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"skyscraper_c1 floor={floor[0]:.3f} z={z_model:.3f} -> {TARGET['x']},{TARGET['y']}")
    print(f"[WRITE] {PLAN}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
