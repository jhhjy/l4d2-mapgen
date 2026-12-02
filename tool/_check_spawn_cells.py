# -*- coding: utf-8 -*-
# 用途：核对每个 info_zombie_spawn 的落点格是否真的连通，
#       并把 origin 第二项是 4 的可疑实体挑出来（引擎报的 (x,4,4) 就是这么来的）。
import json
import re

VMF = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf"
ROUTE = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.route.json"

N = json.load(open(ROUTE, encoding="utf8"))["cells"]["N"]
CELL = 256
X0 = 0
Y0 = 0
edges = json.load(open(ROUTE, encoding="utf8"))["cells"]["edges"]

conn = set()
for a, b in edges:
    conn.add(a)
    conn.add(b)

text = open(VMF, encoding="utf8").read()
blocks = []
cur = None
depth = 0
for line in text.splitlines():
    s = line.strip()
    if s == "entity":
        cur = []
        depth = 0
    elif cur is not None and s == "{":
        depth += 1
    elif cur is not None and s == "}":
        depth -= 1
        if depth == 0:
            blocks.append("\n".join(cur))
            cur = None
    elif cur is not None:
        cur.append(line)

spawns = []
weird = []
for b in blocks:
    kv = dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', b))
    cls = kv.get("classname", "")
    origin = kv.get("origin", "")
    if cls == "info_zombie_spawn":
        spawns.append((kv.get("targetname", "-"), origin, kv.get("population", "-")))
    if origin:
        parts = origin.split()
        if len(parts) == 3 and abs(float(parts[1])) < 8 and abs(float(parts[2])) < 8:
            weird.append((cls, origin, kv.get("targetname", "-")))

print("info_zombie_spawn 总数 =", len(spawns))
bad = 0
for name, origin, pop in spawns:
    p = origin.split()
    x, y = float(p[0]), float(p[1])
    i = int((x - X0) // CELL)
    j = int((y - Y0) // CELL)
    cell = j * N + i
    ok = cell in conn
    if not ok:
        bad += 1
        print("  [落点不在连通格] %-24s origin=%-18s pop=%-8s cell=(%d,%d)" % (name, origin, pop, i, j))
print("落在非连通格的刷怪点 =", bad)

print("\norigin 第二项/第三项都接近 0 的实体（引擎报 (x,4,4) 的可疑来源）：")
for cls, origin, name in weird:
    print("  %-24s origin=%-18s targetname=%s" % (cls, origin, name))
if not weird:
    print("  没有")
