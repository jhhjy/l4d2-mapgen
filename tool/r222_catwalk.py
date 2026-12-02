# -*- coding: utf-8 -*-
"""R222：在 maze_alone 西侧墙加悬挑检修走道与钢楼梯。

参考 brush：x 1780..1804、y 0..256、z 0..280。
走道板：x 2110..2174、y 1792..2048、z 180..192（墙内表面约 x2104）。
外侧护栏：x 2166..2174、y 1792..2048、z 192..252。
三个墙托：x 2050..2142、y 1820/1920/2016 起 24，z 132..180，向墙内嵌 60。
南端钢楼梯：12 级，踏步深 22、升 15，从 y1792 向南降到 y1528。
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
REF_BBOX = (1780, 1804, 0, 256, 0, 280)
BOXES = [
    (2110, 2174, 1792, 2048, 180, 192),  # 走道板
    (2050, 2142, 1820, 1844, 132, 180),  # 墙托 1（嵌墙 60）
    (2050, 2142, 1920, 1944, 132, 180),  # 墙托 2（嵌墙 60）
    (2050, 2142, 2016, 2040, 132, 180),  # 墙托 3（嵌墙 60）
]
# 通透护栏：上下两根横杆 + 5 根立柱，避免整块实体护栏挡成粉墙。
RAILS = [
    (2168, 2172, 1792, 2048, 248, 252),  # 上横杆
    (2168, 2172, 1792, 2048, 212, 216),  # 中横杆
]
for _y in (1792, 1856, 1920, 1984, 2040):
    RAILS.append((2166, 2174, _y, _y + 8, 192, 252))  # 立柱
# 12 级实体踏步：每级从地面砌到踏面，避免悬空；顶步与走道板同高 180。
STAIRS = [
    (2110, 2174, 1792 - 22 * (i + 1), 1792 - 22 * i, 0, 180 - 15 * i)
    for i in range(12)
]
METAL = "metal/metalwall003a"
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
    """生成走道、护栏和墙托。"""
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
    for box in BOXES + STAIRS + RAILS:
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
    print(f"OK added {len(chunks)} brushes (deck 4 + stairs {len(STAIRS)} + rails {len(RAILS)})")


if __name__ == "__main__":
    main()
