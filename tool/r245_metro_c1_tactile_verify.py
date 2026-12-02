# -*- coding: utf-8 -*-
"""R245：校验 metro_c1 8 条下层黄线已换盲道材质。

只回读，不修改 VMF。用字节读取避免 Windows 的通用换行归一化，
再用 srctools 解析确认实体/刷体结构仍完整。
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
TARGET_IDS = [3122, 3129, 4014, 4021, 4906, 4913, 5795, 5802]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def find_brush(text: str, brush_id: int, nl: str) -> tuple[int, int]:
    """按括号配对取出一条 solid；使用传入的换行模式。"""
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
    text = VMF.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in text[:2000] else "\n"
    doc = vmf.VMF.parse(VMF)

    per_brush = {}
    new_faces = 0
    for brush_id in TARGET_IDS:
        start, end = find_brush(text, brush_id, nl)
        block = text[start:end]
        old = block.count(f'"material" "{OLD_MAT}"')
        new = block.count(f'"material" "{NEW_MAT}"')
        per_brush[str(brush_id)] = {"old": old, "new": new}
        new_faces += new
        if old != 0 or new == 0:
            raise RuntimeError(f"brush {brush_id} 回读异常 old={old} new={new}")

    total_old = text.count(f'"material" "{OLD_MAT}"')
    total_new = text.count(f'"material" "{NEW_MAT}"')
    if total_old != 192 or total_new != new_faces:
        raise RuntimeError(f"全图材质面数异常 old={total_old} new={total_new}")

    audit = {
        "round": "R245",
        "map": "metro_c1",
        "change": "8 lower platform edge strips -> coord2map/metro_tactile_yellow",
        "backup": str(BACKUP),
        "vmf_before": {"bytes": (BACKUP / "metro_c1_pre.vmf").stat().st_size, "sha256": sha(BACKUP / "metro_c1_pre.vmf")},
        "vmf_after": {"bytes": VMF.stat().st_size, "sha256": sha(VMF)},
        "target_brush_ids": TARGET_IDS,
        "brush_face_replacements": new_faces,
        "material_totals": {"old_faces": total_old, "new_faces": total_new},
        "per_brush": per_brush,
        "expected_remaining_old_faces": 192,
        "parsed_entities": len(doc.entities),
        "parsed_brushes": len(doc.brushes),
        "geometry_changed": False,
        "entity_changed": False,
        "nav_generate": False,
        "newline_mode": "CRLF" if nl == "\r\n" else "LF",
        "note": "VMF 尾部实体括号修复见 r245_metro_c1_vmf_fix.json；括号修复不是材质替换的一部分。",
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
