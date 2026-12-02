# -*- coding: utf-8 -*-
"""R245：metro_c1 world 刷体原始只读审计。

VMF 尾部实体区有历史 ENT 注入造成的嵌套残留，srctools 无法整体解析。
本脚本只按括号配对读取 world 块内的 solid，统计 parkingstripe 刷体，
不写回、不编译、不启动游戏。
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = ROOT / "maps" / "campaign" / "metro_c1.vmf"
OUT = ROOT / "reports" / "r245_metro_c1_raw_audit.json"

OLD_MAT = "concrete/street_overlay_parkingstripe"
PLANE_RE = re.compile(
    r'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) '
    r'\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) '
    r'\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"'
)
ID_RE = re.compile(r'"id"\s+"(\d+)"')


def find_block(text: str, marker: str) -> tuple[int, int]:
    """从 marker 开始按括号配对返回完整块范围。"""
    start = text.find(marker)
    if start < 0:
        raise RuntimeError(f"找不到块 {marker!r}")
    brace = text.find("{", start)
    depth = 0
    for pos in range(brace, len(text)):
        if text[pos] == "{":
            depth += 1
        elif text[pos] == "}":
            depth -= 1
            if depth == 0:
                return start, pos + 1
    raise RuntimeError(f"块 {marker!r} 括号未闭合")


def main() -> int:
    # 本图是 CRLF；统一成 LF 只用于括号配对，不回写文件。
    text = MAP.read_bytes().decode("utf-8").replace("\r\n", "\n")
    world_start, world_end = find_block(text, "world\n{")
    world = text[world_start:world_end]

    rows = []
    total_solids = 0
    pos = 0
    while True:
        idx = world.find("\tsolid\n\t{", pos)
        if idx < 0:
            break
        start, end = find_block(world, "\tsolid\n\t{") if idx == 0 else (idx, None)
        if end is None:
            # 从当前 brush 起点重新配对，避免复用 world 起点的括号。
            brace = world.find("{", idx)
            depth = 0
            for p in range(brace, len(world)):
                if world[p] == "{":
                    depth += 1
                elif world[p] == "}":
                    depth -= 1
                    if depth == 0:
                        end = p + 1
                        break
            if end is None:
                raise RuntimeError("solid 括号未闭合")
        block = world[idx:end]
        total_solids += 1
        pos = end

        id_match = ID_RE.search(block)
        brush_id = int(id_match.group(1)) if id_match else None
        materials = re.findall(r'"material"\s+"([^"]+)"', block)
        old_faces = sum(1 for mat in materials if mat == OLD_MAT)
        if old_faces == 0:
            continue

        # 从所有侧面三点估包围盒；对于轴对齐刷体已足够。
        xs, ys, zs = [], [], []
        for m in PLANE_RE.finditer(block):
            vals = [float(x) for x in m.groups()]
            xs.extend(vals[0::3])
            ys.extend(vals[1::3])
            zs.extend(vals[2::3])
        if not xs:
            continue
        rows.append({
            "id": brush_id,
            "bbox": [
                round(min(xs), 3), round(min(ys), 3), round(min(zs), 3),
                round(max(xs), 3), round(max(ys), 3), round(max(zs), 3),
            ],
            "top_z": round(max(zs), 3),
            "height": round(max(zs) - min(zs), 3),
            "area_xy": round(max(0.0, (max(xs) - min(xs)) * (max(ys) - min(ys))), 2),
            "old_material_faces": old_faces,
            "materials": dict(sorted(Counter(materials).items())),
        })

    # 轨道/列车关键字在 world 中只可能是 brush 材质或贴图名，不是实体。
    text_lower = text.lower()
    result = {
        "round": "R245",
        "map": "metro_c1",
        "vmf": str(MAP),
        "vmf_bytes": MAP.stat().st_size,
        "world_chars": len(world),
        "world_solid_count": total_solids,
        "parkingstripe_brush_count": len(rows),
        "parkingstripe_face_count": sum(row["old_material_faces"] for row in rows),
        "parkingstripe_top_z_min": min((row["top_z"] for row in rows), default=None),
        "parkingstripe_top_z_max": max((row["top_z"] for row in rows), default=None),
        "parkingstripe_brushes": sorted(rows, key=lambda item: (item["top_z"], item["id"] or 0)),
        "keyword_counts": {
            "func_tracktrain": text_lower.count("func_tracktrain"),
            "path_track": text_lower.count("path_track"),
            "func_train": text_lower.count("func_train"),
            "parkingstripe": text_lower.count("parkingstripe"),
        },
        "vmf_entity_block_parse_error": (
            "srctools 报 Unrecognised block keyvalue entity；尾部缺少 r175 实体闭合括号，"
            "r230 灯实体被嵌套。本轮只读绕过实体，未修改 VMF。"
        ),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"world_solids={total_solids}")
    print(f"parkingstripe brushes={len(rows)} faces={result['parkingstripe_face_count']}")
    for row in sorted(rows, key=lambda item: (item["top_z"], item["id"] or 0)):
        print(row)
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
