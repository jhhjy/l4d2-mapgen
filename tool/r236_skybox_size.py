# 说明：输出 c2 天空盒 solid 的尺寸分布，区分外墙与内部小块。
# -*- coding: utf-8 -*-
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c2.vmf")


def world_block(data: bytes) -> bytes:
    """取 worldspawn。"""
    idx = data.find(b'"classname" "worldspawn"')
    start = data.rfind(b"world", 0, idx)
    brace = data.find(b"{", start)
    depth = 0
    for i in range(brace, len(data)):
        if data[i:i + 1] == b"{":
            depth += 1
        elif data[i:i + 1] == b"}":
            depth -= 1
            if depth == 0:
                return data[start:i + 1]
    raise ValueError


def solids(block: bytes):
    """枚举 solid。"""
    idx = 0
    while True:
        start = block.find(b"\r\n\tsolid\r\n\t{", idx)
        if start < 0:
            return
        brace = block.find(b"{", start)
        depth = 0
        for i in range(brace, len(block)):
            if block[i:i + 1] == b"{":
                depth += 1
            elif block[i:i + 1] == b"}":
                depth -= 1
                if depth == 0:
                    yield block[start:i + 1]
                    idx = i + 1
                    break


def main() -> None:
    """统计尺寸并列出外墙样本。"""
    data = VMF.read_bytes()
    stats = []
    big = []
    for sol in solids(world_block(data)):
        if sol.count(b"Tools/toolsskybox") < 6:
            continue
        pts = re.findall(rb'"plane" "\(([^)]*)\) \(([^)]*)\) \(([^)]*)\)"', sol)
        coords = [[float(v) for v in p.split()] for tri in pts for p in tri]
        x0, x1 = min(p[0] for p in coords), max(p[0] for p in coords)
        y0, y1 = min(p[1] for p in coords), max(p[1] for p in coords)
        z0, z1 = min(p[2] for p in coords), max(p[2] for p in coords)
        stats.append((round(x1 - x0), round(y1 - y0), round(z1 - z0)))
        if x1 - x0 > 1000 or y1 - y0 > 1000:
            big.append((round(x0), round(x1), round(y0), round(y1), round(z0), round(z1)))
    print("total", len(stats))
    print("size top:", Counter(stats).most_common(10))
    print("big count", len(big))
    for row in big[:12]:
        print(row)
    print("overall", min(s[0] for s in big) if big else None)


if __name__ == "__main__":
    main()
