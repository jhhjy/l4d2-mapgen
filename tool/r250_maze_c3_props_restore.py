# -*- coding: utf-8 -*-
"""R250：把旧 maze_c3 BSP 里 5 个 campaign VMF 缺失的后期道具补回。

这些实体是旧 BSP 的独有副本；不补回，重编译会静默丢失。
只追加实体，不改几何、材质或逻辑。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BACKUP = Path(r"D:\L4D2_Work\r250_maze_c3_lowdeck_20261201-122323")
OLD_BSP = BACKUP / "game_maze_c3_pre.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "maze_c3.vmf"
OUT = ROOT / "reports" / "r250_maze_c3_props_restore.json"

TARGETS = [
    "r144_maze_c3_firepipe",
    "r146_maze_c3_barrel",
    "r148_maze_c3_floodlight",
    "r151_maze_c3_generator",
    "r160_maze_c3_trashcan",
]


def sha(data: bytes) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def entity_block(ent, eid: int) -> str:
    """把 BSP 实体转成 VMF entity 块。"""
    lines = ["entity", "{", f'\t"id" "{eid}"']
    for key, value in ent.items():
        lines.append(f'\t"{key}" "{value}"')
    lines += ["}", ""]
    return "\n".join(lines)


def main() -> int:
    """补回目标实体并写审计。"""
    raw = VMF_PATH.read_bytes()
    src = raw.decode("utf-8")
    old = BSP(str(OLD_BSP))
    by_target = {}
    for ent in old.ents.entities:
        tgt = ent.get("targetname")
        if tgt in TARGETS:
            by_target[tgt] = ent
    missing_in_bsp = [t for t in TARGETS if t not in by_target]
    if missing_in_bsp:
        raise RuntimeError(f"旧 BSP 缺目标实体: {missing_in_bsp}")
    missing_in_vmf = [t for t in TARGETS if t not in src]
    if not missing_in_vmf:
        print("NOTHING_TO_RESTORE")
        return 0

    eid = 990300
    added = []
    for tgt in missing_in_vmf:
        ent = by_target[tgt]
        src += "\n" + entity_block(ent, eid) + "\n"
        added.append({
            "targetname": tgt,
            "classname": ent.get("classname"),
            "model": ent.get("model"),
            "origin": ent.get("origin"),
            "id": eid,
        })
        eid += 1
    new_raw = src.encode("utf-8")
    VMF_PATH.write_bytes(new_raw)

    audit = {
        "round": "R250",
        "map": "maze_c3",
        "change": "restore 5 late props before recompile",
        "source_bsp": str(OLD_BSP),
        "old_bytes": len(raw),
        "new_bytes": len(new_raw),
        "old_sha256": sha(raw),
        "new_sha256": sha(new_raw),
        "missing_before": missing_in_vmf,
        "added": added,
        "all_targets_in_new_vmf": all(t in src for t in TARGETS),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
