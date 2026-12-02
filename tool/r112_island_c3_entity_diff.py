# -*- coding: utf-8 -*-
"""R112：island_c3 VMF/BSP 实体差集与出生点只读审计。

用途：
1. 比较 VMF 实体和 BSP ENTITIES 的类名数量，判断是否源/编译产物脱节；
2. 列出 info_player_start / info_survivor_position / info_zombie_spawn；
3. 导出 JSON，供后续完整重建前核对；
4. 不写 BSP/VMF，不启动游戏/编译。
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "island_c3.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / "island_c3.bsp"
OUT = ROOT / "reports" / "r112_island_c3_entity_diff.json"
SPAWN_CLASSES = {
    "info_player_start",
    "info_player_terrorist",
    "info_player_counterterrorist",
    "info_survivor_position",
    "info_survivor_rescue",
    "info_zombie_spawn",
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def ent_snapshot(ent) -> dict:
    return {
        "id": ent["id"],
        "classname": ent["classname"],
        "targetname": ent.get("targetname", ""),
        "origin": ent.get("origin", ""),
        "angles": ent.get("angles", ""),
        "model": ent.get("model", ""),
        "startdisabled": ent.get("startdisabled", ""),
        "spawnflags": ent.get("spawnflags", ""),
    }


def main() -> int:
    vmf = VMF.parse(VMF_PATH)
    bsp = BSP(str(BSP_PATH))

    vmf_classes = Counter(e["classname"] for e in vmf.entities)
    bsp_classes = Counter(e["classname"] for e in bsp.ents.entities)
    all_classes = sorted(set(vmf_classes) | set(bsp_classes))
    class_diff = {
        name: {
            "vmf": vmf_classes.get(name, 0),
            "bsp": bsp_classes.get(name, 0),
            "delta": vmf_classes.get(name, 0) - bsp_classes.get(name, 0),
        }
        for name in all_classes
        if vmf_classes.get(name, 0) != bsp_classes.get(name, 0)
    }

    spawn_vmf = [ent_snapshot(e) for e in vmf.entities if e["classname"] in SPAWN_CLASSES]
    spawn_bsp = [ent_snapshot(e) for e in bsp.ents.entities if e["classname"] in SPAWN_CLASSES]

    lump_names = [
        "ENTITIES", "PAKFILE", "LEAFS", "FACES", "LIGHTING", "LIGHTING_HDR",
        "VISIBILITY", "TEXDATA", "TEXDATA_STRING_DATA", "TEXDATA_STRING_TABLE",
        "GAME_LUMP",
    ]
    lumps = {}
    for name in lump_names:
        try:
            data = bsp.lumps[getattr(BSP_LUMPS, name)].data
        except Exception as exc:
            lumps[name] = {"error": str(exc)}
            continue
        lumps[name] = {"size": len(data), "sha256": sha(data)}

    result = {
        "map": "island_c3",
        "vmf": {
            "path": str(VMF_PATH),
            "size": VMF_PATH.stat().st_size,
            "sha256": sha(VMF_PATH.read_bytes()),
            "entities": len(vmf.entities),
            "brushes": len(list(vmf.brushes)),
        },
        "bsp": {
            "path": str(BSP_PATH),
            "size": BSP_PATH.stat().st_size,
            "sha256": sha(BSP_PATH.read_bytes()),
            "entities": len(bsp.ents.entities),
            "props": len(bsp.props),
            "version": str(bsp.version),
        },
        "class_diff": class_diff,
        "spawn_vmf": spawn_vmf,
        "spawn_bsp": spawn_bsp,
        "lumps": lumps,
        "notes": [
            "本脚本只读，不写 BSP/VMF，不启动游戏/编译。",
            "若 VMF 与 BSP 实体数不同，完整 vbsp 重建会以 VMF 为准，必须先确认差集。",
        ],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "vmf_entities": len(vmf.entities),
        "bsp_entities": len(bsp.ents.entities),
        "vmf_brushes": len(list(vmf.brushes)),
        "bsp_props": len(bsp.props),
        "class_diff": class_diff,
        "out": str(OUT),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
