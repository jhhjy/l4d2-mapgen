# [DSH-AUDIT-20261118]
# 用途：_mm.py 的完整版。build() 可调 loop_p（环线概率），metrics() 输出连通分量、死路深度、
#   最短通路、起终点度数等 12 项指标；主程序扫 (p, N, seed) 矩阵，用来找"像迷宫又好走"的参数组合。
# 这是 _maze_metrics_draft.py 被写坏之后的替代实现，逻辑完整、可直接跑。
import os, random, sys

def build(N, seed, loop_p=0.42):
    random.seed(seed)
    se = set()
    def idx(i, j): return j * N + i
    def ek(a, b): return (a, b) if a < b else (b, a)
    seen = {(0, 0)}; st = [(0, 0)]
    while st:
        i, j = st[-1]
        nb = []
        if i > 0 and (i-1, j) not in seen: nb.append((i-1, j))
        if i < N-1 and (i+1, j) not in seen: nb.append((i+1, j))
        if j > 0 and (i, j-1) not in seen: nb.append((i, j-1))
        if j < N-1 and (i, j+1) not in seen: nb.append((i, j+1))
        if not nb: st.pop(); continue
        x, y = random.choice(nb)
        se.add(ek(idx(i, j), idx(x, y)))
        seen.add((x, y)); st.append((x, y))
    dfs = len(se)
    for j in range(N):
        for i in range(N):
            if i < N-1:
                e = ek(idx(i, j), idx(i+1, j))
                if e not in se and random.random() < loop_p: se.add(e)
            if j < N-1:
                e = ek(idx(i, j), idx(i, j+1))
                if e not in se and random.random() < loop_p: se.add(e)
    return se, dfs

def metrics(N, se):
    def idx(i, j): return j * N + i
    adj = {k: [] for k in range(N*N)}
    for a, b in se:
        adj[a].append(b); adj[b].append(a)
    deg = {k: len(v) for k, v in adj.items()}
    dead = [k for k, d in deg.items() if d == 1]
    corr = [k for k, d in deg.items() if d == 2]
    junc = [k for k, d in deg.items() if d >= 3]
    iso  = [k for k, d in deg.items() if d == 0]
    # 连通分量
    vis = set(); comps = 0
    for s in range(N*N):
        if s in vis: continue
        comps += 1; q = [s]; vis.add(s)
        while q:
            n = q.pop()
            for x in adj[n]:
                if x not in vis: vis.add(x); q.append(x)
    # 死路深度（到最近 junction 或终点的步数）
    depths = []
    for d0 in dead:
        prev, cur, n = None, d0, 0
        while True:
            n += 1
            nxt = [x for x in adj[cur] if x != prev]
            if not nxt: break
            if len(adj[cur]) >= 3 and cur != d0:
                break
            prev, cur = cur, nxt[0]
            if n > 300: break
        depths.append(n)
    # 左下到右上最短通路（无障碍 BFS）
    start, goal = idx(0, 0), idx(N-1, N-1)
    dist = {start: 0}; q = [start]
    while q:
        c = q.pop(0)
        for x in adj[c]:
            if x not in dist:
                dist[x] = dist[c] + 1; q.append(x)
    reach = len(dist)
    return dict(
        cells=N*N, edges=len(se), dfs=dfs,
        dead=len(dead), corr=len(corr), junc=len(junc), iso=len(iso),
        comps=comps, reach=reach,
        dead_ratio=len(dead)/(N*N), corr_ratio=len(corr)/(N*N), junc_ratio=len(junc)/(N*N),
        avg_deg=2*len(se)/(N*N),
        avg_depth=(sum(depths)/len(depths)) if depths else 0,
        max_depth=max(depths) if depths else 0,
        long_dead=sum(1 for d in depths if d >= 4),
        path=dist.get(goal, -1),
        start_deg=deg[idx(0, 0)], end_deg=deg[idx(N-1, N-1)],
    )

if __name__ == "__main__":
    for p in [0.42, 0.28, 0.18, 0.10]:
        for N in [15, 19, 21]:
            for seed in [20261112, 20261113, 20261114]:
                se, dfs = build(N, seed, p)
                m = metrics(N, se)
                print("p=%.2f N=%d seed=%d cells=%d edges=%d avg_deg=%.2f junc=%.3f corr=%.3f dead=%.3f avg_dep=%.2f max_dep=%d long=%d comps=%d reach=%d path=%d s_d=%d e_d=%d" % (
                    p, N, seed, m["cells"], m["edges"], m["avg_deg"], m["junc_ratio"], m["corr_ratio"], m["dead_ratio"],
                    m["avg_depth"], m["max_depth"], m["long_dead"], m["comps"], m["reach"], m["path"], m["start_deg"], m["end_deg"]))
