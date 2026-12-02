# -*- coding: utf-8 -*-
"""迷宫构图度量：从 make_maze_alone.py 的算法复刻布局，输出客观指标。

用法:
    python tool/_maze_metrics_draft.py                 # 默认 N=19, seed=20261112
    python tool/_maze_metrics_draft.py --size 15
    python tool/_maze_metrics_draft.py --size 19 --seed 20261113 --json
    python tool/_maze_metrics_draft.py --sweep         # 扫 (loop_p, N, seed) 矩阵

指标含义（越接近 GOALS 越好）:
    dead_ratio      死路格占比      电影式迷宫 0.12~0.22，纯 DFS 会到 0.35+
    junc_ratio      路口格占比      >=3 通路的格子，通路多样性的体现，0.25~0.40
    loop_ratio      环线边占比      非树边/总边，太高=迷宫感弱，太低=死路太多
    max_depth       最长死路步数    必须受限（<=4~7），否则玩家走进长坑没回报
    long_dead       长死路条数      >=4 步的死路数量
    corr_ratio      走廊格占比      degree==2，太高=单调长蛇
    symmetry        左右/上下对称度 生成对称迷宫会像"假的"
    path_steps      最短通关步数    关卡长度（步数，不是单位）
    start_deg/end_deg 出入口度数    起点/终点不能是死路，否则体验立刻变差

审查备注（2026-11-18）：
    本文件此前被扩写污染过。原版四处坏点：
        import random DV
        len(open_edges obs)
        if i < N - 1inds:
        idx(_ri + War + _dj, ...)
    语法都不过，一次都跑不起来。这里按 _mm2.py 的正确逻辑重写，
    指标口径与文首说明一致，可直接跑。
    原文件备份：_maze_metrics_draft.py.bak-20261118-polluted
"""

import json
import random
import sys

CELL = 256

# 指标目标区间：不是美学，是"玩家在迷宫里不烦、不无聊"的经验值
GOALS = {
    "dead_ratio": (0.04, 0.22),   # 死路格占比
    "corr_ratio": (0.40, 0.68),   # 走廊格占比
    "junc_ratio": (0.25, 0.45),   # 路口格占比
    "loop_ratio": (0.12, 0.40),   # 环线边占比
    "max_depth": (2, 7),          # 最长死路步数
    "symmetry": (0.0, 0.80),      # 对称度上限（别一眼看出是程序生成）
}


def build(N, seed, loop_p=0.18):
    """DFS 生成完美迷宫，再按 loop_p 概率随机加边，把树变成带环的图。

    返回 (边集合, DFS 树边数)。边用无向对 (a, b) 表示，a < b 保证唯一。
    """
    random.seed(seed)
    se = set()

    def idx(i, j):
        # 二维格坐标 -> 一维编号，行优先
        return j * N + i

    def ek(a, b):
        # 无向边标准化：小号在前，避免 (a,b) 和 (b,a) 存两份
        return (a, b) if a < b else (b, a)

    # --- 阶段一：迭代式 DFS，生成一棵覆盖所有格子的树（无环，必定连通）---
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
            # 四周都走过了：回退一格（这个格子就是死路端点）
            st.pop()
            continue
        x, y = random.choice(nb)
        se.add(ek(idx(i, j), idx(x, y)))
        seen.add((x, y))
        st.append((x, y))

    dfs_edges = len(se)  # 树边数 = 格子数 - 1（连通时）

    # --- 阶段二：随机补边，制造环线。补得越多越像"城市"，越少越像"纯迷宫"---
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


def metrics(N, se, dfs):
    """把边集合翻译成 12 项可验收指标。"""
    def idx(i, j):
        return j * N + i

    # 邻接表
    adj = {k: [] for k in range(N * N)}
    for a, b in se:
        adj[a].append(b)
        adj[b].append(a)

    # 度数分布：1=死路，2=走廊，>=3=路口，0=孤立格（正常情况不该有）
    deg = {k: len(v) for k, v in adj.items()}
    dead = [k for k, d in deg.items() if d == 1]
    corr = [k for k, d in deg.items() if d == 2]
    junc = [k for k, d in deg.items() if d >= 3]
    iso = [k for k, d in deg.items() if d == 0]

    # --- 连通分量：应该恰好等于 1 ---
    vis = set()
    comps = 0
    for s in range(N * N):
        if s in vis:
            continue
        comps += 1
        q = [s]
        vis.add(s)
        while q:
            n = q.pop()
            for x in adj[n]:
                if x not in vis:
                    vis.add(x)
                    q.append(x)

    # --- 死路深度：从每个死路端点往里走到最近的岔口，走了几步 ---
    # 深度太长的死路会让玩家白跑一趟，所以要压住上限
    depths = []
    for d0 in dead:
        prev, cur, n = None, d0, 0
        while True:
            n += 1
            nxt = [x for x in adj[cur] if x != prev]
            if not nxt:
                break
            if len(adj[cur]) >= 3 and cur != d0:
                break  # 到岔口就停
            prev, cur = cur, nxt[0]
            if n > 300:
                break  # 防御：环线里可能绕不出来
        depths.append(n)

    # --- 最短通关路径：BFS，从左上角到右下角 ---
    start = idx(0, 0)
    goal = idx(N - 1, N - 1)
    dist = {start: 0}
    q = [start]
    while q:
        c = q.pop(0)
        for x in adj[c]:
            if x not in dist:
                dist[x] = dist[c] + 1
                q.append(x)
    reach = len(dist)

    # --- 对称度：逐格比对左右镜像、上下镜像的度数是否相同 ---
    lr = ud = 0
    for j in range(N):
        for i in range(N):
            if deg[idx(i, j)] != deg[idx(N - 1 - i, j)]:
                lr += 1
            if deg[idx(i, j)] != deg[idx(i, N - 1 - j)]:
                ud += 1
    sym = 1 - (min(lr, ud) / (N * N))

    cells = N * N
    return {
        "cells": cells,
        "edges": len(se),
        "dfs": dfs,
        "dead": len(dead),
        "corr": len(corr),
        "junc": len(junc),
        "iso": len(iso),
        "comps": comps,
        "reach": reach,
        "dead_ratio": len(dead) / cells,
        "corr_ratio": len(corr) / cells,
        "junc_ratio": len(junc) / cells,
        "loop_ratio": (len(se) - dfs) / max(1, len(se)),
        "symmetry": sym,
        "avg_deg": 2 * len(se) / cells,
        "avg_depth": (sum(depths) / len(depths)) if depths else 0,
        "max_depth": max(depths) if depths else 0,
        "long_dead": sum(1 for d in depths if d >= 4),
        "path_steps": dist.get(goal, -1),
        "start_deg": deg[start],
        "end_deg": deg[goal],
    }


def verdict(m):
    """按 GOALS 逐项比对，返回 [(指标, 实测, 结论)]。"""
    out = []
    for k, (lo, hi) in GOALS.items():
        v = m[k]
        if v < lo:
            out.append((k, v, "低"))
        elif v > hi:
            out.append((k, v, "高"))
        else:
            out.append((k, v, "OK"))
    if m["comps"] != 1:
        out.append(("comps", m["comps"], "不连通"))
    if m["start_deg"] < 2:
        out.append(("start_deg", m["start_deg"], "起点是死路"))
    if m["end_deg"] < 2:
        out.append(("end_deg", m["end_deg"], "终点是死路"))
    return out


def one(N, seed, loop_p):
    se, dfs = build(N, seed, loop_p)
    m = metrics(N, se, dfs)
    m["loop_p"] = loop_p
    m["seed"] = seed
    m["N"] = N
    return m


def main(argv):
    N = 19
    seed = 20261112
    loop_p = 0.18
    as_json = False
    sweep = False

    for i, a in enumerate(argv):
        if a == "--size" and i + 1 < len(argv):
            N = int(argv[i + 1])
        elif a == "--seed" and i + 1 < len(argv):
            seed = int(argv[i + 1])
        elif a == "--loop" and i + 1 < len(argv):
            loop_p = float(argv[i + 1])
        elif a == "--json":
            as_json = True
        elif a == "--sweep":
            sweep = True

    if sweep:
        # 扫参数：loop_p 越大环越多、越像城区；越小越像传统迷宫
        for p in (0.42, 0.28, 0.18, 0.10):
            for n in (15, 19, 21):
                for sd in (20261112, 20261113, 20261114):
                    m = one(n, sd, p)
                    print("p=%.2f N=%2d seed=%d | junc=%.3f corr=%.3f dead=%.3f "
                          "loop=%.3f max_dep=%d long=%d comps=%d path=%d s_deg=%d e_deg=%d"
                          % (p, n, sd, m["junc_ratio"], m["corr_ratio"], m["dead_ratio"],
                             m["loop_ratio"], m["max_depth"], m["long_dead"],
                             m["comps"], m["path_steps"], m["start_deg"], m["end_deg"]))
        return 0

    m = one(N, seed, loop_p)
    if as_json:
        print(json.dumps(m, ensure_ascii=False, indent=2))
        return 0

    print("N=%d seed=%d loop_p=%.2f  cells=%d edges=%d dfs=%d"
          % (N, seed, loop_p, m["cells"], m["edges"], m["dfs"]))
    print(" coord: junc=%.3f corr=%.3f dead=%.3f loop=%.3f sym=%.3f"
          % (m["junc_ratio"], m["corr_ratio"], m["dead_ratio"], m["loop_ratio"], m["symmetry"]))
    print(" depth: avg=%.2f max=%d long_dead=%d" % (m["avg_depth"], m["max_depth"], m["long_dead"]))
    print(" path =%d  start_deg=%d end_deg=%d  comps=%d reach=%d/%d"
          % (m["path_steps"], m["start_deg"], m["end_deg"], m["comps"], m["reach"], m["cells"]))
    print("--- 阈值比对 ---")
    bad = 0
    for k, v, tag in verdict(m):
        flag = "" if tag == "OK" else "  <<<"
        print("  %-12s %8.3f  %s%s" % (k, v, tag, flag))
        if tag != "OK":
            bad += 1
    print("RESULT: %s (%d 项越界)" % ("PASS" if bad == 0 else "FAIL", bad))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
