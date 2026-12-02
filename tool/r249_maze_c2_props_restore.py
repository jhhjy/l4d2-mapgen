# -*- coding: utf-8 -*-
"""R249：把 R143–R158 的 6 个后期道具补回 campaign/maze_c2.vmf。

旧 BSP 是这些道具的唯一存活副本之一；campaign VMF 没有它们。
若不补回，重编译会把 R143 消防箱、R150 垃圾箱、R153 发电机、
R155 灭火器、R156 交通桶、R158 塑料箱全部静默丢掉。

只追加实体，不改几何。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OLD_BSP = Path(r"D:\L4D2_Work\r249_maze_c2_uturn_20261201-113157\maze_c2_pre.bsp")
VMF_PATH = ROOT / "maps" / "campaign" / "maze_c2.vmf"
OUT = ROOT / "reports" / "r249_maze_c2_props_restore.json"

TARGETS = [
    "r143_maze_c2_hosebox",
    "r150_maze_c2_dumpster",
    "r153_maze_c2_generator",
    "r155_maze_c2_extinguisher",
    "r156_maze_c2_barrel",
    "r158_maze_c2_crate",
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
    raw = VMF_PATH.read_bytes()
    src = raw.decode("utf-8")
    old = BSP(str(OLD_BSP))
    by_target = {}
    for ent in old.ents.entities:
        tgt = ent.get("targetname")
        if tgt in TARGETS:
            by_target[tgt] = ent
    missing = [t for t in TARGETS if t not in src]
    if [t for t in TARGETS if t not in by_target]:
        raise RuntimeError(f"旧 BSP 缺目标实体: {[t for t in TARGETS if t not in by_target]}")
    missing_in_bsp = [t for t in TARGETS if t not in by_target]
    if missing_in_bsp:
        raise RuntimeError(f"旧 BSP 缺实体: {missing_in_bsp}")

    eid = 990200
    added = []
    for tgt in missing:
        block = entity_block(by_target[tgt], eid)
        eid += 1
        src += "\n" + block + "\n"
        added.append({"targetname": tgt, "classname": by_target[tgt].get("classname"), "id": eid - 1})
    new_raw = src.encode("utf-8")
    VMF_PATH.write_bytes(new_raw)

    audit = {
        "round": "R249",
        "map": "maze_c2",
        "change": "restore 6 late props before recompile",
        "source_bsp": str(OLD_BSP),
        "old_bytes": len(raw),
        "new_bytes": len(new_raw),
        "old_sha256": sha(raw),
        "new_sha256": sha(new_raw),
        "missing_before": missing,
        "added": added,
        "all_targets_in_new_vmf": all(t in src for t in TARGETS),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
