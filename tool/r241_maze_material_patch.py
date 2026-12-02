# -*- coding: utf-8 -*-
"""R241：maze_alone 走道/楼梯钢构材质分层。

只改 x2060..2200 / y1480..2080 / z-10..320 内、仍使用
metal/metalwall003a 的 45 个 brush，不新增/删除几何：
- 走道板与 12 级踏板：metal/metalfloor001a（防滑花纹钢板）
- 上/下横杆与楼梯扶手：metal/stairrail01_clean（灰色栏杆）
- 立柱、底座与楼梯底部支撑：metal/ironmetal01（深色锈铁）

R229 已把这 5 个支撑 brush 改成 ironmetal01；本轮只处理剩余
metalwall003a，避免波及地图其他 83 个同材质墙体。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
OUT = ROOT / "reports" / "r241_maze_alone_material_patch.json"

REGION = (2060.0, 1480.0, -10.0, 2200.0, 2080.0, 320.0)
OLD_MAT = "metal/metalwall003a"
DECK_MAT = "metal/metalfloor001a"
RAIL_MAT = "metal/stairrail01_clean"
POST_MAT = "metal/ironmetal01"

PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
MAT_RE = re.compile(r'"material" "[^"]*"')


def blocks(src: str):
    """遍历全部 solid 块，返回起止位置与原文。"""
    for m in re.finditer(r"solid\s*\{", src):
        start = m.start()
        depth = 0
        for i in range(m.end() - 1, len(src)):
            if src[i] == "{":
                depth += 1
            elif src[i] == "}":
                depth -= 1
                if depth == 0:
                    yield start, i + 1, src[start:i + 1]
                    break


def bbox_of(block: str):
    """从 6 个 plane 提取轴对齐包围盒。"""
    planes = PLANE_RE.findall(block)
    if len(planes) != 6:
        return None
    pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
    return (min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts),
            min(p[2] for p in pts), max(p[2] for p in pts))


def in_region(bb) -> bool:
    return (REGION[0] <= bb[0] and REGION[1] <= bb[2] and REGION[2] <= bb[4]
            and bb[1] <= REGION[3] and bb[3] <= REGION[4] and bb[5] <= REGION[5])


def choose_material(bb) -> str:
    """按包围盒形状分类：整块踏板 / 横杆 / 立柱。"""
    xsize = bb[1] - bb[0]
    ysize = bb[3] - bb[2]
    zsize = bb[5] - bb[4]
    if xsize >= 40.0:
        return DECK_MAT       # 走道板与 64 宽踏板
    if zsize <= 8.0:
        return RAIL_MAT       # 4 厚横杆
    return POST_MAT           # 立柱、底座、楼梯底支撑


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    raw = VMF_PATH.read_bytes()
    src = raw.decode("utf-8")
    chunks = []
    rows = []
    counts = {DECK_MAT: 0, RAIL_MAT: 0, POST_MAT: 0}

    for start, end, block in blocks(src):
        bb = bbox_of(block)
        if bb is None or not in_region(bb):
            continue
        mats = MAT_RE.findall(block)
        if f'"material" "{OLD_MAT}"' not in mats:
            continue
        new_mat = choose_material(bb)
        new_block = MAT_RE.sub(f'"material" "{new_mat}"', block)
        chunks.append((start, end, new_block))
        counts[new_mat] += 1
        rows.append({
            "bbox": [round(v, 2) for v in bb],
            "old": OLD_MAT,
            "new": new_mat,
        })

    if len(chunks) != 45:
        raise RuntimeError(f"只匹配到 {len(chunks)} 个走道 brush，预期 45；未写回")

    # 从后往前替换，避免文本偏移。
    for start, end, new_block in reversed(chunks):
        src = src[:start] + new_block + src[end:]
    new_raw = src.encode("utf-8")
    VMF_PATH.write_bytes(new_raw)

    audit = {
        "round": "R241",
        "map": "maze_alone",
        "change": "walkway/stair steel material layering",
        "region": REGION,
        "old_material": OLD_MAT,
        "materials": {
            "deck_and_steps": DECK_MAT,
            "horizontal_rails": RAIL_MAT,
            "posts_and_supports": POST_MAT,
        },
        "changed_count": len(chunks),
        "counts": counts,
        "old_bytes": len(raw),
        "new_bytes": len(new_raw),
        "old_sha256": sha(raw),
        "new_sha256": sha(new_raw),
        "brushes": rows,
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2)[:8000])
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
