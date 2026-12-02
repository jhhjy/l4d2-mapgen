# -*- coding: utf-8 -*-
"""R245：metro_c1 8 条下层站台边缘黄线换盲道钉材质。

只替换目标 brush 块内的 material 字符串，不增删几何/实体，
不使用 write_text，保持原 CRLF 换行；改后重新用 srctools 解析。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools import vmf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "metro_c1.vmf"
OUT = ROOT / "reports" / "r245_metro_c1_tactile_patch.json"
BACKUP = Path(r"D:\L4D2_Work\r245_metro_c1_tactile_20261201-090651")
OLD_MAT = "concrete/street_overlay_parkingstripe"
NEW_MAT = "coord2map/metro_tactile_yellow"

# 只改 8 条下层水平黄线；32 条上层/墙面黄线保持旧材质。
TARGET_IDS = [3122, 3129, 4014, 4021, 4906, 4913, 5795, 5802]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def find_brush(text: str, brush_id: int, nl: str) -> tuple[int, int]:
    """按括号配对取出一条 solid；适配 VMF 的 CRLF。"""
    marker = f"\tsolid{nl}\t{{{nl}\t\t\"id\" \"{brush_id}\"{nl}"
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
        raise RuntimeError("R245 备份不存在")
    if not VMF.exists():
        raise RuntimeError("metro_c1.vmf 不存在")
    raw = VMF.read_bytes()
    text = raw.decode("utf-8")
    nl = "\r\n" if "\r\n" in text[:2000] else "\n"
    if NEW_MAT in text:
        raise RuntimeError("VMF 已含盲道材质，拒绝重复注入")

    # 先记录目标块，再倒序替换，避免偏移变化。
    blocks = []
    for brush_id in TARGET_IDS:
        start, end = find_brush(text, brush_id, nl)
        block = text[start:end]
        count = block.count(f'"material" "{OLD_MAT}"')
        if count != 5:
            raise RuntimeError(f"brush {brush_id} 旧材质面数 {count} != 5")
        blocks.append((brush_id, start, end, count))

    new_text = text
    replaced = 0
    for brush_id, start, end, count in sorted(blocks, key=lambda row: row[1], reverse=True):
        block = new_text[start:end]
        block = block.replace(f'"material" "{OLD_MAT}"', f'"material" "{NEW_MAT}"')
        new_text = new_text[:start] + block + new_text[end:]
        replaced += count

    VMF.write_bytes(new_text.encode("utf-8"))

    # 回读解析并核对：8 条目标全部无旧材质，全图旧材质剩余 192 面。
    doc = vmf.VMF.parse(VMF)
    check = VMF.read_text(encoding="utf-8")
    per_brush = {}
    for brush_id, _, _, _ in blocks:
        start, end = find_brush(check, brush_id, nl)
        block = check[start:end]
        per_brush[str(brush_id)] = {
            "old": block.count(f'"material" "{OLD_MAT}"'),
            "new": block.count(f'"material" "{NEW_MAT}"'),
        }
    total_old = check.count(f'"material" "{OLD_MAT}"')
    total_new = check.count(f'"material" "{NEW_MAT}"')
    if total_old != 192 or total_new != replaced:
        raise RuntimeError(f"回读异常 old={total_old} new={total_new} replaced={replaced}")

    audit = {
        "round": "R245",
        "map": "metro_c1",
        "change": "8 lower platform edge strips -> coord2map/metro_tactile_yellow",
        "backup": str(BACKUP),
        "vmf_before": {"bytes": (BACKUP / "metro_c1_pre.vmf").stat().st_size, "sha256": sha(BACKUP / "metro_c1_pre.vmf")},
        "vmf_after": {"bytes": VMF.stat().st_size, "sha256": sha(VMF)},
        "target_brush_ids": TARGET_IDS,
        "brush_face_replacements": replaced,
        "material_totals": {"old_faces": total_old, "new_faces": total_new},
        "per_brush": per_brush,
        "parsed_entities": len(doc.entities),
        "parsed_brushes": len(doc.brushes),
        "geometry_changed": False,
        "entity_changed": False,
        "nav_generate": False,
        "newline_mode": "CRLF" if nl == "\r\n" else "LF",
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
