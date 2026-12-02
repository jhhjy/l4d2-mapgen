# -*- coding: utf-8 -*-
"""R244：校验 8 条站台边缘黄线已换材质并写审计。

写入脚本已执行；本脚本只回读，不再次修改 VMF。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "metro_c2.vmf"
OUT = ROOT / "reports" / "r244_metro_c2_tactile_patch.json"
BACKUP = Path(r"D:\L4D2_Work\r244_metro_c2_tactile_20261201-075521")
OLD_MAT = "concrete/street_overlay_parkingstripe"
NEW_MAT = "coord2map/metro_tactile_yellow"
TARGET_IDS = [15307, 15314, 16196, 16203, 17089, 17096, 17981, 17988]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def brush_block(text: str, brush_id: int) -> tuple[int, int]:
    """按括号配对取出一条 solid 块。"""
    marker = f'\tsolid\n\t{{\n\t\t"id" "{brush_id}"\n'
    start = text.find(marker)
    if start < 0:
        raise RuntimeError(f"找不到 brush {brush_id}")
    brace = text.find("{", start)
    depth = 0
    for pos in range(brace, len(text)):
        if text[pos] == "{":
            depth += 1
        elif text[pos] == "}":
            depth -= 1
            if depth == 0:
                return start, pos + 1
    raise RuntimeError(f"brush {brush_id} 括号未闭合")


def main() -> int:
    src = VMF.read_text(encoding="utf-8")
    if NEW_MAT not in src:
        raise RuntimeError("VMF 尚未写入盲道材质")
    per_brush = {}
    new_faces = 0
    for brush_id in TARGET_IDS:
        start, end = brush_block(src, brush_id)
        block = src[start:end]
        old = block.count(f'"material" "{OLD_MAT}"')
        new = block.count(f'"material" "{NEW_MAT}"')
        per_brush[str(brush_id)] = {"old": old, "new": new}
        new_faces += new
        if old != 0 or new == 0:
            raise RuntimeError(f"brush {brush_id} 回读异常 old={old} new={new}")

    total_old = src.count(f'"material" "{OLD_MAT}"')
    total_new = src.count(f'"material" "{NEW_MAT}"')
    if total_old != 192 or total_new != new_faces:
        raise RuntimeError(f"全图材质面数异常 old={total_old} new={total_new}")

    audit = {
        "round": "R244",
        "map": "metro_c2",
        "change": "8 lower platform edge strips: parkingstripe -> tactile yellow",
        "backup": str(BACKUP),
        "vmf_before": {
            "bytes": (BACKUP / "metro_c2_pre.vmf").stat().st_size,
            "sha256": sha(BACKUP / "metro_c2_pre.vmf"),
        },
        "vmf_after": {"bytes": VMF.stat().st_size, "sha256": sha(VMF)},
        "target_brush_ids": TARGET_IDS,
        "brush_face_replacements": new_faces,
        "material_totals": {"old_faces": total_old, "new_faces": total_new},
        "per_brush": per_brush,
        "expected_remaining_old_faces": 192,
        "geometry_changed": False,
        "entity_changed": False,
        "nav_generate": False,
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
