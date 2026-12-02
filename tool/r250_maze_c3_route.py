# -*- coding: utf-8 -*-
"""R250：maze_c3 地面路径只读分析。

在 32 单位网格上做 Dijkstra，避开墙体包围盒（按玩家半径外扩），
找出出生点到南侧出口的可行路线，并标出足够宽的直段，供折返台阶选址。
不改地图。
"""
from __future__ import annotations

import heapq
import json
import math
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
AUDIT = ROOT / "reports" / "r250_maze_c3_geometry_audit.json"
OUT = ROOT / "reports" / "r250_maze_c3_route.json"
CELL = 32
RADIUS = 18

data = json.loads(AUDIT.read_text(encoding="utf-8"))
minx, maxx = data["vmf"]["bounds"]["x"]
miny, maxy = data["vmf"]["bounds"]["y"]
walls = data["walls"]

nx = int((maxx - minx) / CELL) + 1
ny = int((maxy - miny) / CELL) + 1
occ = [[False] * ny for _ in range(nx)]
for w in walls:
    x0, x1, y0, y1 = w["bbox"][0], w["bbox"][1], w["bbox"][2], w["bbox"][3]
    x0 -= RADIUS
    x1 += RADIUS
    y0 -= RADIUS
    y1 += RADIUS
    ix0 = max(0, int(math.floor((x0 - minx) / CELL)))
    ix1 = min(nx - 1, int(math.ceil((x1 - minx) / CELL)))
    iy0 = max(0, int(math.floor((y0 - miny) / CELL)))
    iy1 = min(ny - 1, int(math.ceil((y1 - miny) / CELL)))
    for ix in range(ix0, ix1 + 1):
        for iy in range(iy0, iy1 + 1):
            occ[ix][iy] = True

def cell_of(x, y):
    return (int(round((x - minx) / CELL)), int(round((y - miny) / CELL)))

def pt(ix, iy):
    return (minx + ix * CELL, miny + iy * CELL)

start = cell_of(1920, -200)
goal = cell_of(1920, 3760)
# 出口房间附近可能被墙围住；找目标附近最近的可走格。
if occ[goal[0]][goal[1]]:
    best = None
    for r in range(1, 20):
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                x, y = goal[0] + dx, goal[1] + dy
                if 0 <= x < nx and 0 <= y < ny and not occ[x][y]:
                    d = dx * dx + dy * dy
                    if best is None or d < best[0]:
                        best = (d, x, y)
        if best:
            break
    goal = (best[1], best[2])
print("start", start, pt(*start), "goal", goal, pt(*goal))

INF = 10**18
dist = [[INF] * ny for _ in range(nx)]
prev = {}
q = [(0.0, start[0], start[1])]
dist[start[0]][start[1]] = 0.0
while q:
    d, x, y = heapq.heappop(q)
    if d != dist[x][y]:
        continue
    if (x, y) == goal:
        break
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        nx_, ny_ = x + dx, y + dy
        if not (0 <= nx_ < nx and 0 <= ny_ < ny) or occ[nx_][ny_]:
            continue
        step = math.hypot(dx, dy)
        nd = d + step
        if nd < dist[nx_][ny_]:
            dist[nx_][ny_] = nd
            prev[(nx_, ny_)] = (x, y)
            heapq.heappush(q, (nd, nx_, ny_))

if dist[goal[0]][goal[1]] >= INF:
    raise SystemExit("没有找到从出生点到出口的可行路线")

path = []
cur = goal
while cur != start:
    path.append(cur)
    cur = prev[cur]
path.append(start)
path.reverse()
pts = [pt(x, y) for x, y in path]
print("path_cells", len(path), "distance", round(dist[goal[0]][goal[1]] * CELL, 1))

# 简化路径：只保留方向变化点。
simp = [pts[0]]
last_dir = None
for i in range(1, len(pts)):
    dx = pts[i][0] - pts[i - 1][0]
    dy = pts[i][1] - pts[i - 1][1]
    dirn = (round(dx / CELL), round(dy / CELL))
    if dirn != last_dir:
        if last_dir is not None:
            simp.append(pts[i - 1])
        last_dir = dirn
simp.append(pts[-1])
print("simplified")
for p in simp:
    print(p)

# 找直段：连续方向相同且长度 >= 256 的片段。
segments = []
i = 0
while i < len(pts) - 1:
    j = i + 1
    dx = pts[j][0] - pts[i][0]
    dy = pts[j][1] - pts[i][1]
    while j < len(pts) - 1:
        dx2 = pts[j + 1][0] - pts[j][0]
        dy2 = pts[j + 1][1] - pts[j][1]
        if (dx2, dy2) != (dx, dy):
            break
        j += 1
    length = math.hypot(pts[j][0] - pts[i][0], pts[j][1] - pts[i][1])
    if length >= 256:
        segments.append({"start": pts[i], "end": pts[j], "dir": [dx, dy], "length": round(length, 1)})
    i = j
print("straight_segments")
for s in segments:
    print(s)

OUT.write_text(json.dumps({
    "round": "R250", "map": "maze_c3", "cell": CELL, "radius": RADIUS,
    "start": pt(*start), "goal": pt(*goal),
    "path_cells": len(path), "path_length": round(dist[goal[0]][goal[1]] * CELL, 1),
    "simplified": simp, "straight_segments": segments,
    "path": pts,
}, ensure_ascii=False, indent=2), encoding="utf-8")
print("WROTE", OUT)

