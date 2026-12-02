# -*- coding: utf-8 -*-
"""r182b：在不改几何、只改 route.json 的前提下，试出更明显的 S 形主路。
强制经过台地两端楼梯 (9,4)/(9,10)，只调整台地前后段。
"""
import json
import heapq
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
ROUTE = json.loads((ROOT / "maps" / "maze_route_shape.route.json").read_text(encoding="utf-8"))
N = ROUTE["grid"]["N"]
EDGES = {tuple(e) for e in ROUTE["cells"]["edges"]}
START = (7, 0)
EXIT = (7, 14)
DECK = [(9, j) for j in range(5, 10)]
STAIR_IN = (9, 4)
STAIR_OUT = (9, 10)
DIRS = ((0, 1), (0, -1), (1, 0), (-1, 0))


def search(start, goal, avoid):
    """和生成器同款：直走越久越贵，转弯 +2。"""
    avoid = set(avoid) - {start, goal}
    s, g = start[0] + start[1] * N, goal[0] + goal[1] * N
    heap = [(0.0, 0, s, 0, 0, 0)]
    best = {(s, (0, 0), 0): 0.0}
    par = {}
    seq = 0
    while heap:
        cost, _, cur, di, dj, run = heapq.heappop(heap)
        st = (cur, (di, dj), run)
        if cost > best.get(st, 1e30) + 1e-9:
            continue
        if cur == g:
            goalst = st
            break
        ci, cj = cur % N, cur // N
        for ndi, ndj in DIRS:
            ni, nj = ci + ndi, cj + ndj
            if not (0 <= ni < N and 0 <= nj < N) or (ni, nj) in avoid:
                continue
            nk = ni + nj * N
            if (min(cur, nk), max(cur, nk)) not in EDGES:
                continue
            if (di, dj) == (0, 0):
                step, nr = 1.0, 1
            elif (ndi, ndj) == (di, dj):
                step, nr = 1.0 + max(0, run - 1) * 1.0, run + 1
            elif (ndi, ndj) == (-di, -dj):
                step, nr = 3.0, 1
            else:
                step, nr = 2.0, 1
            nc = cost + step
            ns = (nk, (ndi, ndj), nr)
            if nc + 1e-9 < best.get(ns, 1e30):
                best[ns] = nc
                par[ns] = st
                seq += 1
                heapq.heappush(heap, (nc, seq, nk, ndi, ndj, nr))
    else:
        return []
    cells = []
    while goalst is not None:
        cells.append(goalst[0])
        goalst = par.get(goalst)
    cells.reverse()
    return [(x % N, x // N) for x in cells]


def build(avoid1=(), avoid2=()):
    a = search(START, STAIR_IN, set(DECK) | {STAIR_OUT} | set(avoid1))
    b = search(STAIR_OUT, EXIT, set(DECK) | {STAIR_IN} | set(avoid2))
    if not a or not b:
        return []
    return a + DECK + [STAIR_OUT] + b[1:]


def show(label, p):
    if not p:
        print(label, "NO_PATH")
        return
    ds = []
    for k in range(1, len(p)):
        d = (p[k][0] - p[k - 1][0], p[k][1] - p[k - 1][1])
        ds.append("N" if d == (0, 1) else "S" if d == (0, -1) else "E" if d == (1, 0) else "W")
    print(f"{label}: len={len(p)} dirs={''.join(ds)}")
    print("  " + " ".join(map(str, p)))


variants = [
    ("base", (), ()),
    ("block82", ((8, 2),), ()),
    ("block92", ((9, 2),), ()),
    ("block72", ((7, 2),), ()),
    ("block104", ((10, 4),), ()),
    ("block612", (), ((6, 12),)),
    ("block812", (), ((8, 12),)),
    ("blockS", ((8, 2),), ((6, 12),)),
    ("blockS2", ((9, 2),), ((8, 12),)),
]
for name, a1, a2 in variants:
    show(name, build(a1, a2))
