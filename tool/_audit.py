# [DSH-AUDIT-20261118]
# 用途：迷宫构图验收。MAZE_GATES 是一张"体验导向"的阈值表（不是美学）：路口占比、走廊占比、
#   死路占比、死路深度、环线占比、对称度、起终点度数，任何一项越界直接 FAIL。
# 用法：python _audit.py            # N=19 单次
#       python _audit.py 19 25      # N=19，跑 25 个种子
#       python _audit.py --city     # 看城市 json 的构件数量
# 小问题：L83 `eol = set()` 是死变量，建了没用。
"""迷宫/城市构图验收：按客观阈值判定，输出达标/超标项。

用法:
    python tool/_audit.py            # 迷宫（默认 N=19）
    python tool/_audit.py 19 25      # N=19, 25 个随机种子逐个校验
    python tool/_audit.py --city     # 城市
"""
import os
import sys
import json
import random

CELL = 256

# ---------- 迷宫：可验收阈值（依据游戏内体验定，非抽象美学） ----------
MAZE_GATES = {
    "junc_ratio":   (0.25, 0.45),   # 路口占比：低于=没层次像长蛇，高于=到处能拐没有迷宫感
    "corr_ratio":   (0.45, 0.68),   # 走廊占比：主体空间
    "dead_ratio":   (0.04, 0.14),   # 死路占比：要有探索回报，但不能满地陷阱
    "avg_depth":    (1.8, 3.2),     # 死路平均深度（步）
    "max_depth":    (3, 7),         # 最长死路（步）：太长=走进坑没回报，体验差
    "path_steps":   (None, None),   # 最短通关步数，按 N 单独算
    "start_deg":    (2, 4),         # 起点必须能选方向
    "end_deg":      (2, 4),         # 终点必须能进
    "loop_ratio":   (0.15, 0.40),   # 非树边占比：环太多像操场，太少全是死路
    "symmetry":     (None, 0.75),   # 左右/上下对称度上限，避免一眼程序生成
}

# 通关步数下限：N 越大路径越长，但这张图是"迷宫"不是"长途跋涉"
def path_min(N):
    return int(N * 1.8)


def build(N, seed, loop_p=0.18):
    random.seed(seed)
    se = set()

    def idx(i, j):
        return j * N + i

    def ek(a, b):
        return (a, b) if a < b else (b, a)

    seen = {(0, 0)}
    st = [(0, 0)]
    while st:
        i, j = st[-1]
        nb = []
        if i > 0 and (i - 1, j) not in seen:
            nb.append((i - 1, j))
        if i < N - 1 and (i + 1, j) not in seen:
            nb.append((i + 1, j))
        if j > 0 and (i, j - 1) not in seen:
            nb.append((i, j - 1))
        if j < N - 1 and (i, j + 1) not in seen:
            nb.append((i, j + 1))
        if not nb:
            st.pop()
            continue
        x, y = random.choice(nb)
        se.add(ek(idx(i, j), idx(x, y)))
        seen.add((x, y))
        st.append((x, y))
    dfs_edges = len(se)

    for j in range(N):
        for i in range(N):
            if i < N - 1:
                e = ek(idx(i, j), idx(i + 1, j))
                if e not in se and random.random() < loop_p:
                    se.add(e)
            if j < N - 1:
                e = ek(idx(i, j), idx(i, j + 1))
                if e not in se and random.random() < loop_p:
                    se.add(e)
    return se, dfs_edges


def audit(N, se, dfs):
    def idx(i, j):
        return j * N + i

    eol = set()
    adj = {k: [] for k in range(N * N)}
    for a, b in se:
        adj[a].append(b)
        adj[b].append(a)
    deg = {k: len(v) for k, v in adj.items()}

    dead = [k for k, d in deg.items() if d == 1]
    corr = [k for k, d in deg.items() if d == 2]
    junc = [k for k, d in deg.items() if d >= 3]
    iso = [k for k, d in deg.items() if d == 0]

    depths = []
    for d0 in dead:
        prev, cur, n = None, d0, 0
        while True:
            n += 1
            nxt = [x for x in adj[cur] if x != prev]
            if not nxt:
                break
            if len(adj[cur]) >= 3 and cur != d0:
                break
            prev, cur = cur, nxt[0]
            if n > 300:
                break
        depths.append(n)

    start = idx(0, 0)
    dist = {start: 0}
    q = [start]
    while q:
        c = q.pop(0)
        for x in adj[c]:
            if x not in dist:
                dist[x] = dist[c] + 1
                q.append(x)
    reach = len(dist)

    path = -1
    for tgt in [(N - 1, 0), (0, N - 1)]:
        t = idx(*tgt)
        if t in dist and path == -1:
            path = dist[t]

    loop_edges = len(se) - dfs
    loop_ratio = loop_edges / max(1, len(se))

    n = N
    lr = 0
    ud = 0
    for j in range(N):
        for i in range(N):
            if deg[idx(i, j)] != deg[idx(N - 1 - i, j)]:
                lr += 1
            if deg[idx(i, j)] != deg[idx(i, N - 1 - j)]:
                ud += 1
    sym = 1 - (min(lr, ud) / (N * N))

    m = {
        "junc_ratio": len(junc) / (N * N),

        "corr_ratio": len(corr) / (N * N),
        "dead_ratio": len(dead) / (N * N),
        "avg_depth": (sum(depths) / len(depths)) if depths else 0,
        "max_depth": max(depths) if depths else 0,
        "path_steps": path,
        "start_deg": deg[start],
        "end_deg": deg[idx(N - 1, 0)],
        "loop_ratio": loop_ratio,
        "symmetry": sym,
        "reach": reach,
        "cells": N * N,
    }
    return m


def check(m, N):
    fails = []
    def rng(k):
        return MAZE_GATES[k]

    def bad(k, val, lo=None, hi=None):
        if lo is not None and val < lo:
            fails.append("%s=%.3f < %.2f" % (k, val, lo))
        if hi is not None and val > hi:
            fails.append("%s=%.3f > %.2f" % (k, val, hi))

    for k in ("junc_ratio", "corr_ratio", "dead_ratio", "avg_depth", "max_depth", "loop_ratio", "symmetry"):
        lo, hi = rng(k)
        bad(k, m[k], lo, hi)
    lo, hi = rng("start_deg")
    if not (lo <= m["start_deg"] <= hi):
        fails.append("start_deg=%d not in [%d,%d]" % (m["start_deg"], lo, hi))
    lo, hi = rng("end_deg")
    if not (lo <= m["end_deg"] <= hi):
        fails.append("end_deg=%d not in [%d,%d]" % (m["end_deg"], lo, hi))
    if m["path_steps"] < path_min(N):
        fails.append("path_steps=%d < %d" % (m["path_steps"], path_min(N)))
    if m["reach"] != m["cells"]:
        fails.append("reach=%d != cells=%d (disconnected)" % (m["reach"], m["cells"]))
    return fails


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--city":
        p = json.load(open("maps/citytest.json", encoding="utf8"))
        print("city keys:", list(p.keys()))
        print("buildings:", len(p.get("buildings", [])))
        print("roads:", len(p.get("roads", [])))
        print("trees:", len(p.get("trees", [])))
        sys.exit(0)

    N = int(sys.argv[1]) if len(sys.argv) > 1 else 19
    trials = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    base = 20261112

    allok = 0
    for t in range(trials):
        seed = base + t
        se, dfs = build(N, seed)
        m = audit(N, se, dfs)
        fails = check(m, N)
        tag = "PASS" if not fails else "FAIL"
        print("\n=== N=%d seed=%d  %s ===" % (N, seed, tag))
        print("  cells=%d edges=%d" % (m["cells"], len(se)))
        print("  junc=%.3f corr=%.3f dead=%.3f" % (m["junc_ratio"], m["corr_ratio"], m["dead_ratio"]))
        print("  avg_dep=%.2f max_dep=%d  loop=%.3f sym=%.3f" % (m["avg_depth"], m["max_depth"], m["loop_ratio"], m["symmetry"]))
        print("  path=%d (min %d)  start_deg=%d end_deg=%d  reach=%d/%d" % (
            m["path_steps"], path_min(N), m["start_deg"], m["end_deg"], m["reach"], m["cells"]))
        for f in fails:
            print("    - " + f)
        if not fails:
            allok += 1
    print("\nSUMMARY: %d/%d pass" % (allok, trials))
