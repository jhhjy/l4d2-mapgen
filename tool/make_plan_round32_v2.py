# -*- coding: utf-8 -*-
"""第三十二批 v2：替换三个不合格模型并重算贴地高度。

v1 实拍结论：
- c1 chair_cafeteria 是红色大扶手椅，挡在花坛后，作废；
- c2 plastic_water_jug 太小像土块，作废；
- m1 water_cooler 白瓶过曝且挤在长椅端头，作废。
v2 保留 c3 玩具熊，其余换白塑料椅、木椅、机场排队柱。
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
BSP_PATHS = {
    "skyscraper_c1": ROOT / "maps" / "campaign" / "skyscraper_c1.bsp",
    "skyscraper_c2": ROOT / "maps" / "campaign" / "skyscraper_c2.bsp",
    "skyscraper_c3": ROOT / "maps" / "campaign" / "skyscraper_c3.bsp",
    "metro_c1": ROOT / "maps" / "campaign" / "metro_c1.bsp",
}

# 终选：只保留 x/y，z 由 BSP 地面和模型 hull 重新算，避免手写悬空。
CHOICES = {
    "skyscraper_c1": {
        "target": "c1_detail_cafechair",
        "model": "models/props_urban/plastic_chair001.mdl",
        "x": -2530.0,
        "y": -1955.0,
        "yaw": 0,
        "camera": {"pos": "-2400 -1660 650", "pitch": 18, "yaw": 246},
        "camera2": {"pos": "-2660 -2070 630", "pitch": 20, "yaw": 42},
        "note": "广场咖啡圆桌西侧约130，补一把白塑料椅并朝向圆桌；v2 换掉红色扶手椅，改从西南侧拍，避开花坛遮挡。",
    },
    "skyscraper_c2": {
        "target": "c2_detail_streetchair",
        "model": "models/props_interiors/chair01.mdl",
        "x": 1510.0,
        "y": 1930.0,
        "yaw": 180,
        "camera": {"pos": "1350 1950 410", "pitch": 18, "yaw": 355},
        "camera2": {"pos": "1420 1930 405", "pitch": 27, "yaw": 2},
        "note": "废弃出租车西侧约120，补一把遗落木椅并朝向出租车；v2 换掉太小像土块的水壶，木椅在街面上更可读。",
    },
    "skyscraper_c3": {
        "target": "c3_detail_teddy",
        "model": "models/props_interiors/teddy_bear.mdl",
        "x": 1290.0,
        "y": 2050.0,
        "yaw": 180,
        "camera": {"pos": "1150 2080 435", "pitch": 18, "yaw": 348},
        "camera2": {"pos": "1200 2050 395", "pitch": 30, "yaw": 0},
        "note": "广场喷泉西侧约120，补一只玩具熊并朝向镜头，做撤离时遗落的生活物；v2 压低细节机位，不再被 HUD 底栏挡住。",
    },
    "metro_c1": {
        "target": "m1_detail_linepost",
        "model": "models/props_unique/airport/line_post.mdl",
        "x": -1230.0,
        "y": -1140.0,
        "yaw": 0,
        "camera": {"pos": "-1300 -1370 -620", "pitch": 15, "yaw": 73},
        "camera2": {"pos": "-1250 -1210 -660", "pitch": 28, "yaw": 74},
        "note": "候车长椅东侧约81，补一根机场排队柱，暗示候车队列；v2 换掉过曝饮水机，低机位拍柱身和底座。",
    },
}


def main() -> int:
    v1 = PLAN.with_suffix(".json.v1")
    if not v1.exists():
        shutil.copyfile(PLAN, v1)

    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    for map_name, choice in CHOICES.items():
        bsp = BSP(BSP_PATHS[map_name])
        # 以图内既有道具高度为参考，避免不同地图绝对高度差。
        ref_z = plan["maps"][map_name]["add"][0]["z"]
        floor = find_floor(bsp, choice["x"], choice["y"], ref_z + 900, ref_z - 60)
        if floor is None:
            raise RuntimeError(f"{map_name} 找不到地面")
        hmin, _hmax = model_hull(choice["model"])
        z_model = floor[0] - hmin[2] + 0.5
        plan["maps"][map_name]["camera"] = choice["camera"]
        plan["maps"][map_name]["camera2"] = choice["camera2"]
        plan["maps"][map_name]["add"][0].update({
            "target": choice["target"],
            "model": choice["model"],
            "x": choice["x"],
            "y": choice["y"],
            "z": round(z_model, 6),
            "yaw": choice["yaw"],
            "note": choice["note"],
        })
        print(f"{map_name:15s} {choice['target']:24s} floor={floor[0]:.3f} z={z_model:.3f}")

    plan["theme"] = "城市日常：咖啡椅、街边木椅、喷泉玩具熊、候车排队柱"
    plan["notes"] = "只改 ENTITIES lump，不重编译；四件均为 prop_dynamic_override / solid=0 / 纯视觉。v2 已按首轮实拍替换三件不合格模型。"
    PLAN.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {PLAN}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
