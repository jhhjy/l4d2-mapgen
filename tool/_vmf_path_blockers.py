# -*- coding: utf-8 -*-
# 用途：把 VMF 里所有 brush 的包围盒算出来，筛出与"玩家行进走廊"相交的那些，
#       用来确认卡住位置到底被什么几何挡住（不用进游戏一遍遍试）。
import re
import sys

VMF_PATH = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf"

# 玩家卡住那一段：x 2316~2548（主线通道净宽），y 2050~2560
BX0, BX1 = 1900, 3000
BY0, BY1 = -420, 260

text = open(VMF_PATH, "r", encoding="utf8").read()

# 抓每个 "plane" 三个点；按 entity/brush 顺序聚合太过复杂，
# 这里换个粗暴但够用的办法：按 solid { ... } 块切，块内所有 plane 点算 bbox。
blocks = []
depth = 0
start = None
for i, ch in enumerate(text):
    if ch == "{":
        if depth == 0:
            start = i + 1
        depth += 1
    elif ch == "}":
        depth -= 1
        if depth == 0 and start is not None:
            blocks.append(text[start:i])
            start = None

PLANE_RE = re.compile(r'"plane" "\((-?[\d.]+) (-?[\d.]+) (-?[\d.]+)\) \((-?[\d.]+) (-?[\d.]+) (-?[\d.]+)\) \((-?[\d.]+) (-?[\d.]+) (-?[\d.]+)\)"')

hits = []
for blk in blocks:
    pts = []
    for m in PLANE_RE.finditer(blk):
        g = [float(x) for x in m.groups()]
        pts.append((g[0], g[1], g[2]))
        pts.append((g[3], g[4], g[5]))
        pts.append((g[6], g[7], g[8]))
    if not pts:
        continue
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    z0, z1 = min(zs), max(zs)
    # 只关心跟玩家走廊重叠、并且底面贴近地面的实心块
    if x1 < BX0 or x0 > BX1:
        continue
    if y1 < BY0 or y0 > BY1:
        continue
    if z1 < 1:
        continue
    hits.append((x0, x1, y0, y1, z0, z1, blk[:80].replace("\n", " ")))

print("命中 brush 数 =", len(hits))
for x0, x1, y0, y1, z0, z1, head in sorted(hits, key=lambda h: h[2]):
    print("  x %7.1f~%-7.1f y %7.1f~%-7.1f z %6.1f~%-6.1f" % (x0, x1, y0, y1, z0, z1))
