# -*- coding: utf-8 -*-
"""探测海岛地图里某个坐标附近的 brush 实体/材质（第41轮黑面排查）。
用法：python probe_island_solid.py <x> <y> <z>
只打印包含该 x/y、z 范围接近的 solid 及材质。
"""
import re
import sys
from pathlib import Path

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
X, Y, Z = map(float, sys.argv[1:4])
text = (WS / "maps/campaign/island_c1.vmf").read_text(errors="ignore")

# 抓所有 solid 块（简化：按大括号配对）
solids = []
for m in re.finditer(r"solid\s*\{", text):
    start = m.end() - 1
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                solids.append(text[start:i + 1])
                break

hits = []
for si, s in enumerate(solids):
    mats = re.findall(r'"material" "([^"]+)"', s)
    pts = re.findall(r'"plane" "\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"', s)
    if not pts:
        continue
    xs = [float(p[i]) for p in pts for i in (0, 3, 6)]
    ys = [float(p[i]) for p in pts for i in (1, 4, 7)]
    zs = [float(p[i]) for p in pts for i in (2, 5, 8)]
    if min(xs) - 50 <= X <= max(xs) + 50 and min(ys) - 50 <= Y <= max(ys) + 50 and min(zs) - 50 <= Z <= max(zs) + 50:
        hits.append((si, min(xs), max(xs), min(ys), max(ys), min(zs), max(zs), mats))

print(f"共 {len(solids)} 个 solid，{len(hits)} 个命中 ({X},{Y},{Z})")
for h in hits[:25]:
    print(f"solid#{h[0]} x[{h[1]:.0f},{h[2]:.0f}] y[{h[3]:.0f},{h[4]:.0f}] z[{h[5]:.0f},{h[6]:.0f}] mats={h[7]}")
