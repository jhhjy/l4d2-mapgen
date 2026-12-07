# -*- coding: utf-8 -*-
"""盘点 11 张地图的实体与道具，输出 JSON 供细节落点筛选。

用法：
    python tool/map_props_report.py

输出：
    reports/map_props_20261122.json
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

from srctools import VMF

# 工作根与地图源文件；maze/wheat 不在 campaign 目录，单独列出
ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = {
    "skyscraper_c1": ROOT / "maps" / "campaign" / "skyscraper_c1.vmf",
    "skyscraper_c2": ROOT / "maps" / "campaign" / "skyscraper_c2.vmf",
    "skyscraper_c3": ROOT / "maps" / "campaign" / "skyscraper_c3.vmf",
    "metro_c1": ROOT / "maps" / "campaign" / "metro_c1.vmf",
    "metro_c2": ROOT / "maps" / "campaign" / "metro_c2.vmf",
    "metro_c3": ROOT / "maps" / "campaign" / "metro_c3.vmf",
    "maze_alone": ROOT / "maps" / "maze_alone.vmf",
    "island_c1": ROOT / "maps" / "campaign" / "island_c1.vmf",
    "island_c2": ROOT / "maps" / "campaign" / "island_c2.vmf",
    "island_c3": ROOT / "maps" / "campaign" / "island_c3.vmf",
    "wheat_c1": Path(r"C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf"),
}

PROP_CLASSES = {"prop_static", "prop_dynamic", "prop_physics", "prop_ragdoll"}
LANDMARK_CLASSES = {
    "info_player_start",
    "info_player_terrorist",
    "info_player_counterterrorist",
    "info_player_zombie",
    "env_fog_controller",
    "trigger_multiple",
    "trigger_once",
    "trigger_hurt",
    "func_brush",
    "func_detail",
    "logic_relay",
    "logic_auto",
    "point_spotlight",
    "light_spot",
    "light",
}


def vec_to_list(value: str) -> list[float]:
    """把 VMF 的 "x y z" 字符串转成 float 列表。"""
    try:
        return [float(x) for x in value.replace(",", " ").split()]
    except (ValueError, AttributeError):
        return []


def main() -> int:
    out: dict[str, dict] = {}
    for name, path in MAPS.items():
        if not path.exists():
            print(f"[MISS] {name}: {path}", file=sys.stderr)
            continue
        vmf = VMF.parse(str(path))
        counts: Counter[str] = Counter()
        props: list[dict] = []
        landmarks: list[dict] = []
        model_counts: Counter[str] = Counter()
        for ent in vmf.entities:
            cls = ent.get("classname", "")
            counts[cls] += 1
            if cls in PROP_CLASSES:
                model = ent.get("model", "")
                model_counts[model] += 1
                props.append({
                    "classname": cls,
                    "targetname": ent.get("targetname", ""),
                    "model": model,
                    "origin": ent.get("origin", ""),
                    "angles": ent.get("angles", ""),
                    "skin": ent.get("skin", ""),
                    "solid": ent.get("solid", ""),
                    "modelscale": ent.get("modelscale", ""),
                    "fademaxdist": ent.get("fademaxdist", ""),
                })
            elif cls in LANDMARK_CLASSES:
                landmarks.append({
                    "classname": cls,
                    "targetname": ent.get("targetname", ""),
                    "origin": ent.get("origin", ""),
                    "angles": ent.get("angles", ""),
                    "model": ent.get("model", ""),
                    "startdisabled": ent.get("StartDisabled", ""),
                })
        world = next((e for e in vmf.entities if e.get("classname") == "worldspawn"), None)
        out[name] = {
            "vmf": str(path),
            "vmf_bytes": path.stat().st_size,
            "entity_blocks": len(vmf.entities),
            "brush_count": len(vmf.brushes),
            "world_mins": world.get("world_mins", "") if world else "",
            "world_maxs": world.get("world_maxs", "") if world else "",
            "class_counts": dict(counts.most_common()),
            "prop_count": len(props),
            "model_counts": dict(model_counts.most_common(40)),
            "props": props,
            "landmarks": landmarks,
        }
        print(f"[OK] {name}: entities={len(vmf.entities)} brushes={len(vmf.brushes)} props={len(props)}")

    out_path = ROOT / "reports" / "map_props_20261122.json"
    with out_path.open("w", encoding="utf-8") as file:
        json.dump(out, file, ensure_ascii=False, indent=2)
    print(f"[WRITE] {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
