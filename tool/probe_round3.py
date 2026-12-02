# -*- coding: utf-8 -*-
"""第三轮候选落点探测：把 c2/c3 垃圾箱从广场正中挪到边缘。

只读 BSP，不写入任何地图文件。输出 floor / SOLID / 最近道具距离。
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan_round2 import MODEL_HULL_MIN, HALF, find_floor, contents_at  # noqa: E402

from srctools import Vec  # noqa: E402
from srctools.bsp import BSP  # noqa: E402
from srctools.const import BSPContents  # noqa: E402

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PROPS = json.loads((ROOT / "reports" / "map_props_20261122.json").read_text(encoding="utf-8"))

CASES = {
    "skyscraper_c2": {
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c2.bsp",
        "z_start": 4000,
        "model": "models/props_junk/dumpster_2.mdl",
        "points": [
            (1750, 2050), (1850, 2000), (1950, 1900), (1400, 2050),
            (1600, 1250), (1750, 1200), (1950, 1200), (1300, 1200),
        ],
    },
    "skyscraper_c3": {
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c3.bsp",
        "z_start": 4000,
        "model": "models/props_junk/dumpster_2.mdl",
        "points": [
            (1650, 2050), (1750, 2000), (1500, 2050), (1650, 1200),
            (1750, 1200), (1500, 1200), (1950, 1900), (1350, 2050),
        ],
    },
}


def main() -> int:
    results = {}
    for map_name, cfg in CASES.items():
        bsp = BSP(cfg["bsp"])
        model = cfg["model"]
        floor_z_ref = None
        existing = []
        for ent in PROPS[map_name]["props"]:
            try:
                ox, oy, oz = [float(v) for v in ent["origin"].replace(",", " ").split()[:3]]
            except ValueError:
                continue
            if abs(oz - 380) <= 80:
                existing.append((ox, oy, oz, ent["model"]))

        entries = []
        for x, y in cfg["points"]:
            try:
                floor_z, mat = find_floor(bsp, x, y, cfg["z_start"])
            except RuntimeError as exc:
                entries.append({"x": x, "y": y, "status": f"NO_FLOOR:{exc}"})
                continue
            z = floor_z - MODEL_HULL_MIN[model] + 0.5
            half_x, half_y = HALF[model]
            solid = []
            for sx, sy in [(x, y), (x - half_x, y - half_y), (x - half_x, y + half_y), (x + half_x, y - half_y), (x + half_x, y + half_y)]:
                if contents_at(bsp, sx, sy, z + 30) == BSPContents.SOLID:
                    solid.append([round(sx, 1), round(sy, 1)])
            nearest = None
            for ox, oy, oz, m in existing:
                d = math.hypot(ox - x, oy - y)
                if abs(oz - floor_z) > 120:
                    continue
                if nearest is None or d < nearest[0]:
                    nearest = (d, m, ox, oy)
            status = "OK" if not solid else "SOLID"
            entries.append({
                "x": x, "y": y, "status": status,
                "floor_z": round(floor_z, 2), "mat": mat, "z": round(z, 2),
                "solid_hits": solid,
                "nearest": None if not nearest else {"dist": round(nearest[0], 1), "model": nearest[1], "origin": [nearest[2], nearest[3]]},
            })
            print(f"{map_name:15s} {x:6.0f},{y:6.0f} {status:8s} floor={floor_z:8.2f} z={z:8.2f} nearest={nearest[0] if nearest else -1:6.1f}")
        results[map_name] = entries

    out = ROOT / "reports" / "all_maps_detail_probe_round3_20261122.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
