# -*- coding: utf-8 -*-
"""R224：给 maze_alone 南端 12 级钢梯补外侧连续扶手。

走道栏杆已经到 x2168..2172、顶 z252；楼梯扶手沿同一平面外移 4，
每级一根立柱 + 一段水平扶手，顶步与走道扶手同高，向下逐级降 15。
所有新增 brush 沿用 R222 的 metal/metalwall003a，避免再引入新材料。
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
REF_BBOX = (1780, 1804, 0, 256, 0, 280)
METAL = "metal/metalwall003a"

# 12 级踏步：y 从 1792 向南每级退 22，踏面从 180 每级降 15。
# 扶手外移 4，立柱中心放在每级北缘，扶手覆盖整级踏面。
STAIR_RAILS = []
for i in range(12):
    y0 = 1792 - 22 * i          # 该级北缘
    y1 = y0 - 22                # 该级南缘
    top = 180 - 15 * i          # 该级踏面
    STAIR_RAILS.append((2172, 2178, y0 - 4, y0 + 4, top, top + 72))   # 立柱
    STAIR_RAILS.append((2172, 2178, y1, y0, top + 68, top + 72))       # 水平扶手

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
    """追加楼梯扶手。"""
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
    for box in STAIR_RAILS:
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
    print(f"OK added {len(chunks)} stair-rail brushes")


if __name__ == "__main__":
    main()
