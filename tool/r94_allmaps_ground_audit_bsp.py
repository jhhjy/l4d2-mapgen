# -*- coding: utf-8 -*-
"""R94：15 图静态植被贴地只读审计（BSP-only 版）。

- 不解析 VMF，避开 maze 旧输出格式问题；
- 支撑模型只认正下方、XY 偏差很小的对象；
- 只读，不改任何 BSP/VMF/VPK。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))

from r92_island_c3_groundfix import floor_at, model_hull  # noqa: E402
from srctools import Vec  # noqa: E402
from srctools.bsp import BSP  # noqa: E402

MAPS = [
    ("island_c1", "maps/campaign/island_c1.bsp"),
    ("island_c2", "maps/campaign/island_c2.bsp"),
    ("island_c3", "maps/campaign/island_c3.bsp"),
    ("wheat_c1", "maps/campaign/wheat_c1.bsp"),
    ("wheat_c2", "maps/campaign/wheat_c2.bsp"),
    ("wheat_c3", "maps/campaign/wheat_c3.bsp"),
    ("maze_alone", "maps/maze_alone.bsp"),
    ("maze_c2", "maps/campaign/maze_c2.bsp"),
    ("maze_c3", "maps/maze_c3.bsp"),
    ("metro_c1", "maps/campaign/metro_c1.bsp"),
    ("metro_c2", "maps/campaign/metro_c2.bsp"),
    ("metro_c3", "maps/campaign/metro_c3.bsp"),
    ("skyscraper_c1", "maps/campaign/skyscraper_c1.bsp"),
    ("skyscraper_c2", "maps/campaign/skyscraper_c2.bsp"),
    ("skyscraper_c3", "maps/campaign/skyscraper_c3.bsp"),
]

OUT = ROOT / "reports" / "r94_allmaps_ground_audit.json"


def main() -> int:
    hull_cache = {}
    def hull(model: str):
        key = model.split("#")[0]
        if key not in hull_cache:
            try:
                hull_cache[key] = model_hull(model)
            except Exception:
                hull_cache[key] = None
        return hull_cache[key]

    result = []
    for name, bsp_rel in MAPS:
        bsp_path = ROOT / bsp_rel
        row = {"map": name, "bsp": str(bsp_path)}
        if not bsp_path.exists():
            row["error"] = "missing"
            result.append(row)
            continue
        bsp = BSP(str(bsp_path))
        row["bsp_props"] = len(bsp.props)
        row["ents"] = len(list(bsp.ents.entities))
        foliage = []
        for i, prop in enumerate(bsp.props):
            model = str(prop.model)
            if "props_foliage" not in model.lower():
                continue
            h = hull(model)
            if h is None:
                continue
            hmin, _hmax = h
            o = Vec(prop.origin)
            sc = prop.scaling
            base = o.z + hmin[2] * sc.z
            floor = floor_at(bsp, o.x, o.y, o.z + 800, o.z - 2500)
            floor_z = floor[0] if floor else None

            support_top = None
            support_model = None
            support_dist = None
            for j, other in enumerate(bsp.props):
                if j == i:
                    continue
                oh = hull(str(other.model))
                if oh is None:
                    continue
                ohmin, ohmax = oh
                os = other.scaling
                rx = max(abs(ohmin[0]), abs(ohmax[0])) * os.x
                ry = max(abs(ohmin[1]), abs(ohmax[1])) * os.y
                dx = abs(other.origin.x - o.x)
                dy = abs(other.origin.y - o.y)
                # 收紧到正下方 35% 半径，避免远处花盆被误当支撑。
                if dx > rx * 0.35 or dy > ry * 0.35:
                    continue
                top = other.origin.z + ohmax[2] * os.z
                if top > base + 8:
                    continue
                if support_top is None or top > support_top:
                    support_top = top
                    support_model = str(other.model).split("#")[0]
                    support_dist = round(max(dx, dy), 3)

            if floor_z is None and support_top is None:
                continue
            support_z = floor_z if floor_z is not None else support_top
            if support_top is not None and (support_z is None or support_top > support_z):
                support_z = support_top
            if support_z is None:
                continue
            drop = o.z - (support_z - hmin[2] * sc.z + 0.5)
            if drop <= 8:
                continue
            foliage.append({
                "index": i,
                "model": model.split("#")[0],
                "old": [round(o.x, 3), round(o.y, 3), round(o.z, 3)],
                "drop": round(drop, 3),
                "new_z": round(support_z - hmin[2] * sc.z + 0.5, 3),
                "support_z": round(support_z, 3),
                "support_model": support_model,
                "support_dist": support_dist,
                "support_mat": floor[1] if floor else None,
                "selected": bool(drop >= 25 and (support_model or floor_z is not None)),
            })

        row["foliage_candidates"] = len(foliage)
        row["selected"] = [x for x in foliage if x["selected"]]
        row["selected_count"] = len(row["selected"])
        row["top"] = sorted(foliage, key=lambda x: -x["drop"])[:10]
        result.append(row)
        print(f"{name}: props={len(bsp.props)} foliage={len(foliage)} selected={len(row['selected'])}")
        for x in row["selected"][:8]:
            print(f"  i={x['index']} drop={x['drop']} new_z={x['new_z']} support={x['support_model'] or x['support_mat']} {x['model']}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
