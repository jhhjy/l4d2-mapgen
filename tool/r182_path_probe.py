# -*- coding: utf-8 -*-
"""r182 路线形状试验：在现有开放边图上比较“直线惩罚”和“折返代价”的路线。
不生成 VMF，只用于挑参数；确认形状后再改进 make_maze_alone.py。
"""
import json
import heapq
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
ROUTE = json.loads((ROOT / "maps/maze_route_test.route.json").read_text(encoding="utf-8"))
N = ROUTE["grid"]["N"]
EDGES = {tuple(e) for e in ROUTE["cells"]["edges"]}
START = (7, 0)
EXIT = (7, 14)
DECK_RUN = [(9, j) for j in range(5, 10)]

DIRS = [(0, 1), (0, -1), (1, 0), (-1, 0)]


def nbrs(cell, avoid):
    i, j = cell
    for di, dj in DIRS:
        ni, nj = i + di, j + dj
        if not (0 <= ni < N and 0 <= nj < N):
            continue
        if (ni, nj) in avoid:
            continue
        a, b = (i * N + j), (ni * N + nj)
        if (min(a, b), max(a, b)) in EDGES:
            yield (ni, nj), (di, dj)


def search(start, goal, avoid, turn=2.0, straight=1.0, max_states=200000):
    """Dijkstra：状态=格子+进入方向+已连续同向步数；直线越长单价越高。"""
    # 起点方向用一个不存在的 (2,0)，第一步不计算转向。
    heap = [(0.0, 0, start[0], start[1], 2, 0, 0)]
    best = {(start, (2, 0), 0): 0.0}
    parent = {}
    goal_state = None
    n = 0
    while heap:
        cost, _, ci, cj, ddi, ddj, run = heapq.heappop(heap)
        state = ((ci, cj), (ddi, ddj), run)
        if cost > best.get(state, 1e30) + 1e-9:
            continue
        if (ci, cj) == goal:
            goal_state = state
            break
        n += 1
        if n > max_states:
            return []
        for nb, nd in nbrs((ci, cj), avoid):
            if (ddi, ddj) == (2, 0):
                step = 1.0
                nr = 1
            elif nd == (ddi, ddj):
                # 连续直线越久，下一步越贵；这是打断 7 格直段的关键。
                step = 1.0 + max(0, run - 1) * straight
                nr = run + 1
            elif nd == (-ddi, -ddj):
                step = 1.0 + turn * 2.0
                nr = 1
            else:
                step = 1.0 + turn
                nr = 1
            nc = cost + step
            ns = (nb, nd, nr)
            if nc + 1e-9 < best.get(ns, 1e30):
                best[ns] = nc
                parent[ns] = state
                heapq.heappush(heap, (nc, n, nb[0], nb[1], nd[0], nd[1], nr))
    if goal_state is None:
        return []
    states = []
    cur = goal_state
    while cur is not None:
        states.append(cur)
        cur = parent.get(cur)
    states.reverse()
    cells = [s[0] for s in states]
    # 去掉不同方向进入同一格造成的环，保证 route.json 的 pathCells 是简单折线。
    out = []
    seen = {}
    for idx, cell in enumerate(cells):
        if cell in seen:
            cut = seen[cell] + 1
            out = out[:cut]
            seen = {c: k for k, c in enumerate(out)}
        out.append(cell)
        seen[cell] = len(out) - 1
    return out


def metrics(path, label):
    if not path:
        print(f"{label}: NO_PATH")
        return
    turns = 0
    maxrun = 0
    run = 1
    for k in range(1, len(path)):
        d = (path[k][0] - path[k - 1][0], path[k][1] - path[k - 1][1])
        if k == 1:
            run = 1
            continue
        pd = (path[k - 1][0] - path[k - 2][0], path[k - 1][1] - path[k - 2][1])
        if d == pd:
            run += 1
        else:
            turns += 1
            maxrun = max(maxrun, run)
            run = 1
    maxrun = max(maxrun, run)
    deck = [c for c in DECK_RUN if c in path]
    print(f"{label}: len={len(path)} turns={turns} maxstraight={maxrun} deck={len(deck)}/5")
    print("  " + " -> ".join(f"{c}" for c in path))


for straight in (0.6, 1.0, 1.6):
    for turn in (1.0, 2.0, 3.0):
        # 强制穿过 deck：先到 (9,5)，再走直段到 (9,9)，最后去出口；两段都把台地内部挡掉。
        # 台地两端楼梯占的是 (9,4)/(9,10)，路线必须真的踩到这两格；
        # 否则只是从侧边绕过 128 高的台面，玩家上不去。
        avoid1 = set(DECK_RUN) | {(9, 3)}
        a = search(START, (9, 4), avoid1, turn=turn, straight=straight)
        avoid2 = set(DECK_RUN) | {(9, 11)}
        b = search((9, 10), EXIT, avoid2, turn=turn, straight=straight)
        path = (a if a else []) + DECK_RUN + [(9, 10)] + (b[1:] if b else [])
        metrics(path, f"stairs straight={straight} turn={turn}")
    print()
