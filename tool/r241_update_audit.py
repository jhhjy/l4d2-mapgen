# -*- coding: utf-8 -*-
"""R241 审计收口：写入区域 brush 材质计数、PAKFILE/NAV 修复与最终 console。"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "maze_alone.bsp"
OLD_PATH = Path(r"D:\L4D2_Work\r241_maze_alone_steel_20261201-052612\maze_alone_pre.bsp")
AUDIT = ROOT / "reports" / "r241_maze_alone_final_audit.json"
PATCH = ROOT / "reports" / "r241_maze_alone_material_patch.json"
CONSOLE = ROOT / "reports" / "r241_maze_alone_final_console.json"

REGION = (2060.0, 1480.0, -10.0, 2200.0, 2080.0, 320.0)


def brush_bbox(br):
    vals = [[], [], []]
    for side in br.sides:
        n = side.plane.normal
        d = side.plane.dist
        axis = max(range(3), key=lambda i: abs((n.x, n.y, n.z)[i]))
        vals[axis].append(d if (n.x, n.y, n.z)[axis] > 0 else -d)
    if any(not v for v in vals):
        return None
    return (min(vals[0]), max(vals[0]), min(vals[1]), max(vals[1]), min(vals[2]), max(vals[2]))


def in_region(bb):
    return (REGION[0] <= bb[0] and REGION[1] <= bb[2] and REGION[2] <= bb[4]
            and bb[1] <= REGION[3] and bb[3] <= REGION[4] and bb[5] <= REGION[5])


def region_materials(path: Path) -> dict:
    b = BSP(str(path))
    counts = Counter()
    total = 0
    for br in b.brushes:
        bb = brush_bbox(br)
        if bb and in_region(bb):
            total += 1
            counts[Counter(side.texinfo.mat for side in br.sides).most_common(1)[0][0]] += 1
    return {"brushes": total, "materials": dict(counts)}


def main() -> int:
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    patch = json.loads(PATCH.read_text(encoding="utf-8"))
    console = json.loads(CONSOLE.read_text(encoding="utf-8"))
    old = region_materials(OLD_PATH)
    new = region_materials(BSP_PATH)

    audit["region_brush_materials"] = {
        "region": REGION,
        "old": old,
        "new": new,
        "metalwall003a_removed_from_region": old["materials"].get("metal/metalwall003a", 0) - new["materials"].get("metal/metalwall003a", 0),
        "counts_from_vmf_patch": patch["counts"],
        "changed_brushes": patch["changed_count"],
    }
    audit["pakfile_restore"] = {
        "source": str(OLD_PATH),
        "old_pak_bytes": 2379050,
        "entries": 95,
        "cubemaps": 2,
        "vhv": 92,
        "dct": "stringtable_dictionary.dct",
        "reason": "VBSP 重编译丢弃旧 PAKFILE；不恢复会丢 DCT 与静态道具 HDR 顶点光照",
    }
    audit["nav_policy"] = {
        "nav_generate_rerun": False,
        "reason": "只改材质，几何/NAV 节点未变；NAV v16 头 bsp_size 从 9844228 同步到 11364143",
    }
    audit["compile"] = {
        "vbsp_exit": 0,
        "vvis_exit": 0,
        "vrad_exit": 0,
        "leak": False,
        "pre_pak_bsp_bytes": 9071860,
        "final_bsp_bytes": BSP_PATH.stat().st_size,
        "vrad_mode": "-hdr -final（未加 -StaticPropLighting）",
    }
    audit["final_console"] = console
    audit["known_warnings"] = [
        "env_cubemap used on world geometry without rebuilding map. . ignoring: metal/metalfloor001a",
    ]
    audit["camera_evidence"] = {
        "screenshot": str(ROOT / "reports" / "r241_maze_alone_steel_walkway.png"),
        "coords_server": "2140 2040 264",
        "angle_server": "45 270 0",
        "client_view_fix": "SnapEyeAngles(QAngle(45,270,0))",
        "temporary_camera_removed_from_game": True,
        "temporary_entity_removed_from_final_bsp": True,
    }
    audit["next"] = "R242 优先 metro_c3 或 skyscraper_c3 的最弱项；maze_alone 的 env_cubemap 警告列入已知非致命项"
    audit["pass"] = bool(
        new["brushes"] == 51
        and new["materials"].get("metal/metalwall003a", 0) == 0
        and new["materials"].get("metal/metalfloor001a", 0) == 13
        and new["materials"].get("metal/stairrail01_clean", 0) == 14
        and new["materials"].get("metal/ironmetal01", 0) == 23
        and console["pass"]
        and audit["bsp"]["dct"] == ["stringtable_dictionary.dct"]
        and audit["bsp"]["vhv_count"] == 92
        and audit["nav"]["new_bsp_size"] == BSP_PATH.stat().st_size
    )
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit["region_brush_materials"], ensure_ascii=False, indent=2))
    print("PASS", audit["pass"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
