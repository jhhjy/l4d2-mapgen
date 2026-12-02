# -*- coding: utf-8 -*-
"""R232 第三探针：island 三图的实体模型清单 + 候选海岸模型 hull。

只读；用于确认哪些海岸类模型已在本图动态实体里出现过（已被 precache）。
"""
from __future__ import annotations

import re
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from r92_island_c3_groundfix import model_hull  # noqa: E402

MAPS = ["island_c1", "island_c2", "island_c3"]
CANDIDATES = [
    "models/props_urban/life_ring001.mdl",
    "models/props_urban/buoy001.mdl",
    "models/props_urban/buoy002.mdl",
    "models/props_urban/tire001.mdl",
    "models/props_junk/wood_pallet001a.mdl",
    "models/props_crates/static_crate_40.mdl",
    "models/props_equipment/cooler.mdl",
    "models/props_debris/wood_beam01a.mdl",
    "models/props_foliage/swamp_rock02_grass.mdl",
    "models/props_urban/highway_barrel001.mdl",
]


def ents(bsp: Path):
    """解析 ENTITIES lump 为字典列表。"""
    raw = bsp.read_bytes()
    off, length = struct.unpack_from("<ii", raw, 12)
    text = raw[off:off + length].decode("utf-8", "replace")
    return [{m[0]: m[1] for m in re.findall(r'"([^"]+)"\s+"([^"]*)"', b)} for b in re.findall(r"\{[^{}]*\}", text)]


def main() -> None:
    """打印各图动态模型与候选 hull。"""
    for name in MAPS:
        rows = ents(ROOT / "maps" / "campaign" / f"{name}.bsp")
        models = Counter(r["model"] for r in rows if "model" in r)
        print(f"--- {name}: ents={len(rows)} distinct_models={len(models)} ---")
        for m, n in models.most_common():
            print(f"  {n:3d} {m}")
        print("  coastal:", {k: v for k, v in models.items() if any(t in k for t in ("life_ring", "buoy", "boat", "cooler", "tire", "debris"))})

    print("--- candidate hulls ---")
    for m in CANDIDATES:
        try:
            hmin, hmax = model_hull(m)
            print(f"{m:52s} min=({hmin[0]:.1f},{hmin[1]:.1f},{hmin[2]:.1f}) max=({hmax[0]:.1f},{hmax[1]:.1f},{hmax[2]:.1f})")
        except Exception as e:
            print(f"{m:52s} ERR {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
