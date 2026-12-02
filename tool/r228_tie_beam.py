# -*- coding: utf-8 -*-
"""R228：把 R227 的两根走道支撑柱连成门式支撑架。

在南北两柱之间加一根水平钢梁：
x2160..2176 / y1878..2002 / z96..112。
梁底离地 96，高于玩家身高，不挡庭院通行；只加 1 个 brush。
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
REF_BBOX = (1780, 1804, 0, 256, 0, 280)
METAL = "metal/metalwall003a"
BOX = (2160, 2176, 1878, 2002, 96, 112)

PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
ID_RE = re.compile(r'"id" "(\d+)"')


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


def map_block(block: str, box: tuple[float, ...]) -> str:
    """按参考包围盒缩放到目标盒。"""
    def one(text: str) -> str:
        x, y, z = (float(v) for v in text.split())
        nx = box[0] + (x - REF_BBOX[0]) / (REF_BBOX[1] - REF_BBOX[0]) * (box[1] - box[0])
        ny = box[2] + (y - REF_BBOX[2]) / (REF_BBOX[3] - REF_BBOX[2]) * (box[3] - box[2])
        nz = box[4] + (z - REF_BBOX[4]) / (REF_BBOX[5] - REF_BBOX[4]) * (box[5] - box[4])
        return f"{nx:g} {ny:g} {nz:g}"

    return PLANE_RE.sub(
        lambda m: f'"plane" "({one(m.group(1))}) ({one(m.group(2))}) ({one(m.group(3))})"',
        block,
    )


def main() -> None:
    """追加门式水平梁。"""
    src = VMF_PATH.read_text(encoding="utf-8")
    ref = None
    for start, end, block in blocks(src):
        planes = PLANE_RE.findall(block)
        if len(planes) != 6:
            continue
        pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
        bb = (min(p[0] for p in pts), max(p[0] for p in pts),
              min(p[1] for p in pts), max(p[1] for p in pts),
              min(p[2] for p in pts), max(p[2] for p in pts))
        if all(abs(a - b) < 2 for a, b in zip(bb, REF_BBOX)):
            ref = (end, block)
            break
    if ref is None:
        raise RuntimeError("找不到参考 brush")

    end, block = ref
    nid = max(int(x) for x in ID_RE.findall(src)) + 1
    b = map_block(block, BOX)
    b = re.sub(r'"material" "[^"]*"', f'"material" "{METAL}"', b)
    b = ID_RE.sub(lambda _m: f'"id" "{nid}"', b, count=1)
    VMF_PATH.write_text(src[:end] + "\n\t" + b + src[end:], encoding="utf-8")
    print("OK added 1 tie beam")


if __name__ == "__main__":
    main()
