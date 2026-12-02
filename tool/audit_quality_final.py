# -*- coding: utf-8 -*-
"""11 图质量审计：对比 final 烘焙前后的 light/HDR/cubemap，并统计 VMF 关键实体。
用法: python tool/audit_quality_final.py
"""
from __future__ import annotations

import json
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_ROOT = ROOT / "maps" / "campaign"
BACKUP = ROOT / "maps" / "_quality_backup_20261124"
BATCH = ROOT / "reports" / "all_maps_quality_final_bake_20261124.json"
OUT = ROOT / "reports" / "map_quality_audit_20261124.json"

MAPS = [
    ("skyscraper_c1", ROOT / "maps/campaign/skyscraper_c1.bsp", VMF_ROOT / "skyscraper_c1.vmf"),
    ("skyscraper_c2", ROOT / "maps/campaign/skyscraper_c2.bsp", VMF_ROOT / "skyscraper_c2.vmf"),
    ("skyscraper_c3", ROOT / "maps/campaign/skyscraper_c3.bsp", VMF_ROOT / "skyscraper_c3.vmf"),
    ("metro_c1", ROOT / "maps/campaign/metro_c1.bsp", VMF_ROOT / "metro_c1.vmf"),
    ("metro_c2", ROOT / "maps/campaign/metro_c2.bsp", VMF_ROOT / "metro_c2.vmf"),
    ("metro_c3", ROOT / "maps/campaign/metro_c3.bsp", VMF_ROOT / "metro_c3.vmf"),
    ("maze_alone", ROOT / "maps/maze_alone.bsp", ROOT / "maps/maze_alone.vmf"),
    ("island_c1", ROOT / "maps/campaign/island_c1.bsp", VMF_ROOT / "island_c1.vmf"),
    ("island_c2", ROOT / "maps/campaign/island_c2.bsp", VMF_ROOT / "island_c2.vmf"),
    ("island_c3", ROOT / "maps/campaign/island_c3.bsp", VMF_ROOT / "island_c3.vmf"),
    ("wheat_c1", ROOT / "maps/campaign/wheat_c1.bsp", Path(r"C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf")),
]
KEYS = ["prop_static", "prop_dynamic", "light", "light_spot", "env_cubemap",
        "env_fog_controller", "env_sun", "env_tonemap_controller", "color_correction"]


def lumps(data: bytes):
    return [struct.unpack_from("<iii4s", data, 12 + i * 16) for i in range(64)]


def lump_size(data: bytes, idx: int) -> int:
    return lumps(data)[idx][1]


def vmf_counts(path: Path):
    if not path.exists():
        return {k: None for k in KEYS}
    text = path.read_text(encoding="utf-8", errors="ignore")
    out = {}
    for key in KEYS:
        out[key] = len(re.findall(r'"classname"\s+"%s"' % key, text))
    return out


def main():
    batch = {}
    if BATCH.exists():
        for item in json.loads(BATCH.read_text(encoding="utf-8")):
            batch[item["map"]] = item
    rows = []
    for name, bsp, vmf in MAPS:
        backup = BACKUP / f"{bsp.name}.before-quality.bsp"
        before = backup.read_bytes() if backup.exists() else b""
        after = bsp.read_bytes()
        row = {
            "map": name,
            "vmf": str(vmf) if vmf.exists() else None,
            "bsp": str(bsp),
            "bsp_bytes_before_final": len(before),
            "bsp_bytes_after_final": len(after),
            "ldr_before_final": lump_size(before, 8) if before else None,
            "ldr_after_final": lump_size(after, 8),
            "hdr_before_final": lump_size(before, 53) if before else None,
            "hdr_after_final": lump_size(after, 53),
            "worldlights_before_final": lump_size(before, 15) if before else None,
            "worldlights_after_final": lump_size(after, 15),
            "worldlights_hdr_after_final": lump_size(after, 54),
            "cubemap_lump_before_final": lump_size(before, 42) if before else None,
            "cubemap_lump_after_final": lump_size(after, 42),
            "vmf_entities": vmf_counts(vmf),
            "batch": batch.get(name),
        }
        rows.append(row)
    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT}")
    for r in rows:
        print(f"{r['map']:14s} LDR {r['ldr_before_final']}->{r['ldr_after_final']} "
              f"HDR {r['hdr_before_final']}->{r['hdr_after_final']} "
              f"cub {r['cubemap_lump_after_final']} static {r['vmf_entities']['prop_static']}")


if __name__ == "__main__":
    main()
