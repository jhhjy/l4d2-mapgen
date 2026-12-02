# -*- coding: utf-8 -*-
"""R236：统计 func_detail 7501 中靠近海岸的草地顶面，准备改成沙/岩。"""
from __future__ import annotations

import re
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c2.vmf")
COORD = re.compile(r"\(([-0-9.]+) ([-0-9.]+) ([-0-9.]+)\)")


def parse_solids(text: str):
    """粗解析 7501 实体内的 solid 块。"""
    start = text.index('"id" "7501"')
    end = text.index("entity", start + 10)
    chunk = text[start:end]
    for m in re.finditer(r"solid\s*\{", chunk):
        s = chunk.index("{", m.start())
        depth = 0
        i = s
        while i < len(chunk):
            if chunk[i] == "{":
                depth += 1
            elif chunk[i] == "}":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        yield chunk[m.start():i + 1]


def main() -> None:
    """输出海岸候选面统计。"""
    text = VMF.read_text(encoding="utf-8", errors="ignore")
    total = grass = coast = 0
    zs = []
    for solid in parse_solids(text):
        total += 1
        if '"material" "coord2map/island_grass"' not in solid:
            continue
        grass += 1
        pts = [tuple(map(float, m.groups())) for m in COORD.finditer(solid)]
        maxh = max(max(abs(x), abs(y)) for x, y, z in pts)
        if maxh > 4000:
            coast += 1
            zs.append((maxh, min(z for _, _, z in pts), max(z for _, _, z in pts)))
    print("SOLIDS", total, "GRASS", grass, "COAST_GRASS", coast)
    print("COAST_Z", (min(z[1] for z in zs), max(z[2] for z in zs)) if zs else None)
    print("SAMPLE", sorted(zs, reverse=True)[:8])


if __name__ == "__main__":
    main()
