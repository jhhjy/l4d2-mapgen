# -*- coding: utf-8 -*-
"""R250：maze_c3 真实可走路径复核（含中央柱与所有实体刷）。

上一版只读 walls（窄墙），漏掉了 1825..2015 / 1825..2015 的中央
金属柱和危险条纹基座，导致错误地得出“纯直线”结论。本脚本把所有
从地面起、高于 36 的非 tools solid 都当障碍，按玩家半径 18 外扩，
重新跑 Dijkstra。只读，不改地图。
"""
from __future__ import annotations

import heapq
import json
import math
import re
from pathlib import Path

from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "maze_c3.vmf"
OUT = ROOT / "reports" / "r250_maze_c3_route_v2.json"
CELL = 32
RADIUS = 18

PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
MAT_RE = re.compile(r'"material" "([^"]+)"')


def block_end(src: str, open_brace: int) -> int:
    """从 { 开始做括号配对，返回对应 } 之后的位置。"""
    depth = 0
    in_quote = False
    esc = False
    for i in range(open_brace, len(src)):
        ch = src[i]
        if in_quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_quote = False
            continue
        if ch == '"':
            in_quote = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError("VMF 括号不配对")


def parse_solids(src: str):
    """提取所有 solid 的轴对齐包围盒、材质与 height。"""
    rows = []
    for m in re.finditer(r"\bsolid\s*\{", src):
        s = m.start()
        ob = src.index("{", s)
        e = block_end(src, ob)
        block = src[s:e]
        planes = PLANE_RE.findall(block)
        if len(planes) != 6:
            continue
        pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
        bb = (min(p[0] for p in pts), max(p[0] for p in pts),
              min(p[1] for p in pts), max(p[1] for p in pts),
              min(p[2] for p in pts), max(p[2] for p in pts))
        mats = [m.lower() for m in MAT_RE.findall(block)]
        if any(m.startswith("tools/") for m in mats):
            continue
        rows.append({"bbox": bb, "materials": sorted(set(mats))})
    return rows


def main() -> int:
    """跑真实路径并输出简化段。"""
    src = VMF_PATH.read_bytes().decode("utf-8")
    solids = parse_solids(src)
    minx = min(s["bbox"][0] for s in solids)
    maxx = max(s["bbox"][1] for s in solids)
    miny = min(s["bbox"][2] for s in solids)
    maxy = max(s["bbox"][3] for s in solids)
    # 只把玩家会撞到的立体当障碍：从地面起，高于 36，且不是薄地板。
    obstacles = []
    for s in solids:
        b = s["bbox"]
        if b[4] <= 16 and b[5] >= 36 and b[5] - b[4] >= 36:
            obstacles.append(s)
    nx = int((maxx - minx) / CELL) + 1
    ny = int((maxy - miny) / CELL) + 1
    occ = [[False] * ny for _ in range(nx)]
    for s in obstacles:
        x0, x1, y0, y1 = s["bbox"][0], s["bbox"][1], s["bbox"][2], s["bbox"][3]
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

    start = cell_of(1920, -196)
    goal = cell_of(1920, 3740)
    if occ[goal[0]][goal[1]]:
        best = None
        for r in range(1, 30):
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
    print("obstacles", len(obstacles), "of solids", len(solids))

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
        "round": "R250",
        "map": "maze_c3",
        "source": str(VMF_PATH),
        "cell": CELL,
        "radius": RADIUS,
        "obstacle_count": len(obstacles),
        "solid_count": len(solids),
        "start": pt(*start),
        "goal": pt(*goal),
        "path_cells": len(path),
        "path_length": round(dist[goal[0]][goal[1]] * CELL, 1),
        "simplified": simp,
        "straight_segments": segments,
        "path": pts,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
