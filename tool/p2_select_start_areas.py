# -*- coding: utf-8 -*-
# P2第2步选区：围绕 info_player_start(2325.17,-538.71,z1312) 的出生/安全屋相关区。
# 口径：起点所在区（XY 命中、z=1300 行走面）+ 与其四方向直连、同层(z≈1300)、
# 且在主连通分量内的邻居，形成出生屋/门口簇。打印候选清单供人工依据登记。
import sys, math
sys.path.insert(0, __file__.rsplit("\\", 1)[0])
import nav_parser

NAV = r"D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover.nav"
SPAWN = (2325.17, -538.71, 1312.0)
nav = nav_parser.parse_nav(NAV)
areas = {a["id"]: a for a in nav["areas"]}

# 主连通分量（BFS 从最大分量）
from collections import deque
adj = {a["id"]: set() for a in nav["areas"]}
for a in nav["areas"]:
    for d in ("north", "east", "south", "west"):
        for t in a["connect"].get(d, []):
            if t in adj:
                adj[a["id"]].add(t); adj[t].add(a["id"])
seen = set(); main_id = None; main_size = 0
for s in adj:
    if s in seen: continue
    q = deque([s]); seen.add(s); comp = []
    while q:
        c = q.popleft(); comp.append(c)
        for nb in adj[c]:
            if nb not in seen: seen.add(nb); q.append(nb)
    if len(comp) > main_size: main_size, main_id = len(comp), s
# 重算主分量成员
seen = set(); q = deque([main_id]); seen.add(main_id); main_comp = set()
while q:
    c = q.popleft(); main_comp.add(c)
    for nb in adj[c]:
        if nb not in seen: seen.add(nb); q.append(nb)

# 起点 XY 命中区（z=1300 行走面）
def xy_hit(a, x, y):
    return (x < a["se"][0] and x > a["nw"][0] and
            y < a["se"][1] and y > a["nw"][1])

starts = [a["id"] for a in nav["areas"] if xy_hit(a, SPAWN[0], SPAWN[1])]
print("起点XY命中区:", starts)

sel = set()
for sid in starts:
    a = areas[sid]
    if abs(a["center"][2] - 1300) < 30 and sid in main_comp:
        sel.add(sid)
        for d in ("north", "east", "south", "west"):
            for nb in a["connect"].get(d, []):
                b = areas.get(nb)
                if b and abs(b["center"][2] - 1300) < 30 and nb in main_comp:
                    sel.add(nb)

print("选中出生/安全屋区:", sorted(sel))
for sid in sorted(sel):
    a = areas[sid]
    d = math.hypot(a["center"][0]-SPAWN[0], a["center"][1]-SPAWN[1])
    print("  id=%d d=%.1f cz=%.1f nw=(%.0f,%.0f) se=(%.0f,%.0f) conn=%s" % (
        sid, d, a["center"][2], a["nw"][0], a["nw"][1], a["se"][0], a["se"][1],
        {k: v for k, v in a["connect"].items() if v}))
