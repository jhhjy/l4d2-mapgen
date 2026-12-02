# 调试：统计主路径每格的西/南侧是否有墙，找出可放半宽路障的格
import json

r = json.load(open(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_route_test.route.json", encoding="utf8"))
N = r["cells"]["N"]
edges = {tuple(e) for e in r["cells"]["edges"]}
adj = {i: set() for i in range(N * N)}
for a, b in edges:
    adj[a].add(b); adj[b].add(a)
path = [tuple(c) for c in r["quest"]["pathCells"]]
print("path", path)
for k in range(3, len(path) - 3):
    i, j = path[k]
    prev, nxt = path[k - 1], path[k + 1]
    v = prev[1] != nxt[1]
    side_a = (i - 1, j) if v else (i, j - 1)
    side_b = (i + 1, j) if v else (i, j + 1)
    has_a = side_a[0] >= 0 and side_a[1] >= 0 and side_a[0] < N and side_a[1] < N and (j * N + i) in adj[side_a[1] * N + side_a[0]]
    # 上句方向写反了，直接用双向集合判断
    has_a = (side_a[1] * N + side_a[0]) in adj[j * N + i]
    has_b = (side_b[1] * N + side_b[0]) in adj[j * N + i] if 0 <= side_b[0] < N and 0 <= side_b[1] < N else False
    print((i, j), "v" if v else "h", "west/south", has_a, "east/north", has_b, "deg", len(adj[j * N + i]))
