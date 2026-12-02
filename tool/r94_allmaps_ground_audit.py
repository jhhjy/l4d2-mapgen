# -*- coding: utf-8 -*-
"""R94：15 图静态植被贴地只读审计。

复用 R92 的 BSP 向下射线、模型 hull、花盆/岩石支撑判断。
只读，不改任何 BSP/VMF/VPK。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))

from r92_island_c3_groundfix import floor_at, model_hull  # noqa: E402
from srctools import VMF, Vec  # noqa: E402
from srctools.bsp import BSP  # noqa: E402

MAPS = [
    ("island_c1", "maps/campaign/island_c1.vmf", "maps/campaign/island_c1.bsp"),
    ("island_c2", "maps/campaign/island_c2.vmf", "maps/campaign/island_c2.bsp"),
    ("island_c3", "maps/campaign/island_c3.vmf", "maps/campaign/island_c3.bsp"),
    ("wheat_c1", "maps/campaign/wheat_c1.vmf", "maps/campaign/wheat_c1.bsp"),
    ("wheat_c2", "maps/campaign/wheat_c2.vmf", "maps/campaign/wheat_c2.bsp"),
    ("wheat_c3", "maps/campaign/wheat_c3.vmf", "maps/campaign/wheat_c3.bsp"),
    ("maze_alone", "maps/maze_alone.vmf", "maps/maze_alone.bsp"),
    ("maze_c2", "maps/campaign/maze_c2.vmf", "maps/campaign/maze_c2.bsp"),
    ("maze_c3", "maps/maze_c3.vmf", "maps/maze_c3.bsp"),
    ("metro_c1", "maps/campaign/metro_c1.vmf", "maps/campaign/metro_c1.bsp"),
    ("metro_c2", "maps/campaign/metro_c2.vmf", "maps/campaign/metro_c2.bsp"),
    ("metro_c3", "maps/campaign/metro_c3.vmf", "maps/campaign/metro_c3.bsp"),
    ("skyscraper_c1", "maps/campaign/skyscraper_c1.vmf", "maps/campaign/skyscraper_c1.bsp"),
    ("skyscraper_c2", "maps/campaign/skyscraper_c2.vmf", "maps/campaign/skyscraper_c2.bsp"),
    ("skyscraper_c3", "maps/campaign/skyscraper_c3.vmf", "maps/campaign/skyscraper_c3.bsp"),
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
    for name, vmf_rel, bsp_rel in MAPS:
        vmf_path = ROOT / vmf_rel
        bsp_path = ROOT / bsp_rel
        row = {"map": name, "vmf": str(vmf_path), "bsp": str(bsp_path)}
        if not vmf_path.exists() or not bsp_path.exists():
            row["error"] = "missing"
            result.append(row)
            continue
        vmf = VMF.parse(vmf_path)
        bsp = BSP(str(bsp_path))
        static_ents = [e for e in vmf.entities if e["classname"] == "prop_static"]
        row["vmf_props"] = len(static_ents)
        row["bsp_props"] = len(bsp.props)
        row["ents"] = len(list(bsp.ents.entities))
        if len(static_ents) != len(bsp.props):
            row["error"] = f"prop count mismatch {len(static_ents)} vs {len(bsp.props)}"
            result.append(row)
            continue

        foliage = []
        support_sets = {}
        # 先建立一次支撑模型 hull 缓存；支撑判断只对候选 drop > 8 的对象跑。
        for i, (ent, prop) in enumerate(zip(static_ents, bsp.props)):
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
            if floor_z is None:
                continue
            drop = o.z - (floor_z - hmin[2] * sc.z + 0.5)
            if drop <= 8:
                continue

            support_top = None
            support_model = None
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
                if abs(other.origin.x - o.x) > rx * 0.75:
                    continue
                if abs(other.origin.y - o.y) > ry * 0.75:
                    continue
                top = other.origin.z + ohmax[2] * os.z
                if top < floor_z - 2:
                    continue
                if top <= base + 8 and (support_top is None or top > support_top):
                    support_top = top
                    support_model = str(other.model).split("#")[0]
            support_z = floor_z
            if support_top is not None and support_top > support_z:
                support_z = support_top
            new_z = round(support_z - hmin[2] * sc.z + 0.5, 3)
            foliage.append({
                "index": i,
                "model": model.split("#")[0],
                "old": [round(o.x, 3), round(o.y, 3), round(o.z, 3)],
                "drop": round(drop, 3),
                "new_z": new_z,
                "support_z": round(support_z, 3),
                "support_model": support_model,
                "support_mat": floor[1] if floor else None,
                "selected": bool(support_model or drop >= 25),
            })

        row["foliage_candidates"] = len(foliage)
        row["selected"] = [x for x in foliage if x["selected"]]
        row["selected_count"] = len(row["selected"])
        row["top"] = sorted(foliage, key=lambda x: -x["drop"])[:8]
        result.append(row)
        print(f"{name}: props={len(bsp.props)} foliage={len(foliage)} selected={len(row['selected'])}")
        for x in row["selected"][:6]:
            print(f"  i={x['index']} drop={x['drop']} new_z={x['new_z']} support={x['support_model'] or x['support_mat']} {x['model']}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
