# -*- coding: utf-8 -*-
"""R229：把 R227/R228 的支撑架 5 个 brush 换成深色铁材质。

目标 brush 包围盒固定，逐个匹配后只改该 solid 内的 material，
不影响走道、楼梯、扶手或其他墙体。
材质 metal/ironmetal01 已确认存在于 pak01_dir.vpk。
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
METAL = "metal/ironmetal01"

TARGETS = [
    (2156, 2180, 1854, 1886, 0, 8),
    (2160, 2176, 1862, 1878, 8, 180),
    (2156, 2180, 1994, 2026, 0, 8),
    (2160, 2176, 2002, 2018, 8, 180),
    (2160, 2176, 1878, 2002, 96, 112),
]
PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
MAT_RE = re.compile(r'"material" "[^"]*"')


def blocks(src: str):
    """遍历所有 solid 块。"""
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
    """取 solid 的轴对齐包围盒。"""
    planes = PLANE_RE.findall(block)
    if len(planes) != 6:
        return None
    pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
    return (min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts),
            min(p[2] for p in pts), max(p[2] for p in pts))


def main() -> None:
    """只替换 5 个支撑架 brush 的材质。"""
    src = VMF_PATH.read_text(encoding="utf-8")
    chunks = []
    changed = 0
    for start, end, block in blocks(src):
        bb = bbox_of(block)
        if bb is None:
            continue
        if any(all(abs(a - b) <= 1 for a, b in zip(bb, t)) for t in TARGETS):
            new_block = MAT_RE.sub(f'"material" "{METAL}"', block)
            chunks.append((start, end, new_block))
            changed += 1
    if changed != len(TARGETS):
        raise RuntimeError(f"只匹配到 {changed} 个支撑架 brush，预期 {len(TARGETS)}")

    # 从后往前替换，避免偏移
    for start, end, new_block in reversed(chunks):
        src = src[:start] + new_block + src[end:]
    VMF_PATH.write_text(src, encoding="utf-8")
    print(f"OK changed {changed} support brushes to {METAL}")


if __name__ == "__main__":
    main()
