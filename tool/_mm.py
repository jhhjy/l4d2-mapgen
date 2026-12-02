# [DSH-AUDIT-20261118]
# 用途：迷宫 DFS 生成 + 42% 随机加边，只打印边数。快速试 N / seed 参数用。
# 注意：这是早期简化版，完整度量版见 _mm2.py；_maze_metrics_draft.py 已因污染废弃。
import os, random, sys
CELL = 256

def build(N, seed):
    random.seed(seed)
    se = set()
    def idx(i, j): return j * N + i
    def ek(a, b): return (a, b) if a < b else (b, a)
    seen = {(0, 0)}
    st = [(0, 0)]
    while st:
        i, j = st[-1]
        nb = []
        if i > 0 and (i-1, j) not in seen: nb.append((i-1, j))
        if i < N-1 and (i+1, j) not in seen: nb.append((i+1, j))
        if j > 0 and (i, j-1) not in seen: nb.append((i, j-1))
        if j < N-1 and (i, j+1) not in seen: nb.append((i, j+1))
        if not nb:
            st.pop(); continue
        x, y = random.choice(nb)
        se.add(ek(idx(i, j), idx(x, y)))
        seen.add((x, y)); st.append((x, y))
    dfs = len(se)
    for j in range(N):
        for i in range(N):
            if i < N-1:
                e = ek(idx(i, j), idx(i+1, j))
                if e not in se and random.random() < 0.42: se.add(e)
            if j < N-1:
                e = ek(idx(i, j), idx(i, j+1))
                if e not in se and random.random() < 0.42: se.add(e)
    return se, dfs

if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 15
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20261112
    e, dfs = build(N, seed)
    print("N=", N, "dfs_edges=", dfs, "total_edges=", len(e))
