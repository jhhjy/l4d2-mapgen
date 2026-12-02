# -*- coding: utf-8 -*-
"""R227：给 maze_alone 西墙悬挑走道补两根落地钢支撑柱。

走道板 x2110..2174 / y1792..2048 / z180..192，墙托在 y1820/1920/2016。
支柱避开门架与楼梯，放在 y1862 与 y2002，柱脚带 24x32 底座板。
材质沿用 metal/metalwall003a；只加 2 柱 + 2 底座，共 4 个 brush。
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
REF_BBOX = (1780, 1804, 0, 256, 0, 280)
METAL = "metal/metalwall003a"

BOXES = [
    (2156, 2180, 1854, 1886, 0, 8),    # 南柱底座板
    (2160, 2176, 1862, 1878, 8, 180),  # 南柱
    (2156, 2180, 1994, 2026, 0, 8),    # 北柱底座板
    (2160, 2176, 2002, 2018, 8, 180),  # 北柱
]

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
    """追加两根支撑柱。"""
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
    chunks = []
    for box in BOXES:
        b = map_block(block, box)
        b = re.sub(r'"material" "[^"]*"', f'"material" "{METAL}"', b)

        def repl(_m: re.Match[str]) -> str:
            nonlocal nid
            out = f'"id" "{nid}"'
            nid += 1
            return out

        b = ID_RE.sub(repl, b)
        chunks.append(b)
    VMF_PATH.write_text(src[:end] + "\n\t" + "\n\t".join(chunks) + src[end:], encoding="utf-8")
    print(f"OK added {len(chunks)} support brushes")


if __name__ == "__main__":
    main()
