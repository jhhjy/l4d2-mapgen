# 全量材质审计：统计 15 张 VMF 的材质引用次数，找出占比最高的“待优化”材质。
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = {
    "city_c1": ROOT / "maps/campaign/skyscraper_c1.vmf",
    "city_c2": ROOT / "maps/campaign/skyscraper_c2.vmf",
    "city_c3": ROOT / "maps/campaign/skyscraper_c3.vmf",
    "metro_c1": ROOT / "maps/campaign/metro_c1.vmf",
    "metro_c2": ROOT / "maps/campaign/metro_c2.vmf",
    "metro_c3": ROOT / "maps/campaign/metro_c3.vmf",
    "maze_alone": ROOT / "maps/maze_alone.vmf",
    "maze_c2": ROOT / "maps/campaign/maze_c2.vmf",
    "maze_c3": ROOT / "maps/maze_c3.vmf",
    "island_c1": ROOT / "maps/campaign/island_c1.vmf",
    "island_c2": ROOT / "maps/campaign/island_c2.vmf",
    "island_c3": ROOT / "maps/campaign/island_c3.vmf",
    "wheat_c1": ROOT / "maps/campaign/wheat_c1.vmf",
    "wheat_c2": ROOT / "maps/campaign/wheat_c2.vmf",
    "wheat_c3": ROOT / "maps/campaign/wheat_c3.vmf",
}

# 这些是已经确认有问题的旧材质，优先改造。
BAD_HINTS = {
    "concrete/cinderwall02": "城市奶油白砖墙主材",
    "concrete/blacktop_ext_01": "旧黑沥青",
    "concrete/blacktop_ext_02": "旧黑沥青",
    "concrete/blacktop_ext_03": "旧黑沥青",
    "concrete/blacktop_ext_04": "旧黑沥青",
    "concrete/blacktop_ext_05": "旧黑沥青",
    "concrete/blend_sidewalk_01": "人行道，偏亮",
    "coord2map/facade_concrete": "城市立面，偏亮",
    "coord2map/facade_office_night": "夜景办公楼，可能偏平",
    "coord2map/facade_brick_night": "夜景砖楼",
    "coord2map/facade_glass_night": "夜景玻璃楼",
    "coord2map/window_lit": "发光窗",
    "coord2map/window_glass": "窗玻璃",
    "nature/dirt_ext_01": "泥土/地表",
    "tile/yellow02": "黄色瓷砖，容易脏",
}


def audit(path: Path) -> dict:
    text = path.read_text(errors="ignore")
    mats = re.findall(r'"material"\s+"([^"]+)"', text)
    counts = Counter(mats)
    return {
        "faces": len(mats),
        "unique": len(counts),
        "top": counts.most_common(30),
    }


def main() -> None:
    data = {}
    for name, path in MAPS.items():
        if not path.exists():
            print(f"MISSING {name}: {path}")
            continue
        data[name] = audit(path)
        print(f"\n=== {name}: faces={data[name]['faces']} unique={data[name]['unique']} ===")
        for mat, n in data[name]["top"][:12]:
            hint = BAD_HINTS.get(mat, "")
            print(f"{n:5d}  {mat}  {hint}")

    out = ROOT / "reports" / "r81_material_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print(f"\nwritten {out}")


if __name__ == "__main__":
    main()
