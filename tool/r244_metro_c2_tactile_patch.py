# -*- coding: utf-8 -*-
"""R244：把 metro_c2 8 条下层站台边缘黄线换成盲道钉材质。

只替换 brush 的 material 字符串，不增删几何/实体，不跑 nav_generate。
8 条 brush 顶面 z=-666、厚 6，是四组下层站台的内边缘黄线。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "metro_c2.vmf"
OUT = ROOT / "reports" / "r244_metro_c2_tactile_patch.json"
BACKUP = Path(r"D:\L4D2_Work\r244_metro_c2_tactile_20261201-075521")
OLD_MAT = "concrete/street_overlay_parkingstripe"
NEW_MAT = "coord2map/metro_tactile_yellow"

# R244 审计确认的 8 条下层水平黄线；上层 z=-558 的 32 条不动。
TARGET_IDS = [15307, 15314, 16196, 16203, 17089, 17096, 17981, 17988]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def brush_block(text: str, brush_id: int) -> tuple[int, int]:
    """按括号配对取出一条 solid 块，避免误改同材质其他 brush。"""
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
    if not BACKUP.exists():
        raise RuntimeError("R244 备份不存在")
    src = VMF.read_text(encoding="utf-8")
    if NEW_MAT in src:
        raise RuntimeError("VMF 已含 R244 盲道材质，拒绝重复注入")

    blocks = []
    for brush_id in TARGET_IDS:
        start, end = brush_block(src, brush_id)
        blocks.append((brush_id, start, end))

    total_faces = 0
    new_src = src
    for brush_id, start, end in sorted(blocks, key=lambda x: x[1], reverse=True):
        block = new_src[start:end]
        count = block.count(f'"material" "{OLD_MAT}"')
        if count == 0:
            raise RuntimeError(f"brush {brush_id} 没有旧黄线材质")
        block = block.replace(f'"material" "{OLD_MAT}"', f'"material" "{NEW_MAT}"')
        new_src = new_src[:start] + block + new_src[end:]
        total_faces += count

    VMF.write_text(new_src, encoding="utf-8")

    # 回读：8 个目标块内全部替换，且全图剩余旧黄线 brush 数量应为 32。
    check = VMF.read_text(encoding="utf-8")
    section_counts = {}
    for brush_id, _, _ in blocks:
        start, end = brush_block(check, brush_id)
        block = check[start:end]
        section_counts[str(brush_id)] = {
            "old": block.count(f'"material" "{OLD_MAT}"'),
            "new": block.count(f'"material" "{NEW_MAT}"'),
        }
    total_new = check.count(f'"material" "{NEW_MAT}"')
    total_old = check.count(f'"material" "{OLD_MAT}"')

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
        "brush_face_replacements": total_faces,
        "material_totals": {"old": total_old, "new": total_new},
        "per_brush": section_counts,
        "expected_remaining_old": 32,
        "geometry_changed": False,
        "entity_changed": False,
        "nav_generate": False,
    }
    if total_old != 32 or total_new != total_faces or any(
        v["old"] != 0 or v["new"] == 0 for v in section_counts.values()
    ):
        raise RuntimeError(f"回读异常：old={total_old} new={total_new} faces={total_faces}")
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
