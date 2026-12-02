import sys, json, collections
from pathlib import Path
from srctools.bsp import BSP
from srctools.const import BSPContents

bsp = BSP(sys.argv[1])
step = 64


def contents_at(x, y, z):
    node = bsp.vis_tree()
    while hasattr(node, "plane"):
        n = node.plane.normal
        d = n.x * x + n.y * y + n.z * z - node.plane.dist
        node = node.child_pos if d < 0 else node.child_neg
    return node.contents


ents = list(bsp.ents.entities)
start = None
for e in ents:
    if e["classname"] == "info_player_start":
        p = [float(v) for v in e["origin"].split()]
        start = (p[0], p[1], p[2] + 32)
        break
if start is None:
    print("NO START"); raise SystemExit

targets = {}
for e in ents:
    c = e["classname"]
    if c == "trigger_finale" and "origin" in e:
        p = [float(v) for v in e["origin"].split()]
        targets["end"] = (p[0], p[1], p[2] + 32)
    if c in ("weapon_item_spawn", "prop_dynamic", "prop_static", "info_target") and "origin" in e:
        p = [float(v) for v in e["origin"].split()]
        if e.get("targetname") in ("maze_entrance", "maze_exit"):
            targets[e["targetname"]] = (p[0], p[1], p[2] + 32)
        elif p[2] < -300:
            targets.setdefault("subway", (p[0], p[1], p[2] + 32))
        elif p[2] > 700:
            targets.setdefault("high", (p[0], p[1], p[2] + 32))

# roof targets from generation stats
try:
    stats = json.load(open(str(Path(sys.argv[1]).with_suffix(".json"))))
    for i, b in enumerate(stats.get("buildings", [])[:6]):
        poly = b.get("poly", [])
        if not poly:
            continue
        cx = sum(p[0] for p in poly) / len(poly)
        cy = sum(p[1] for p in poly) / len(poly)
        targets[f"roof{i}"] = (cx, cy, b.get("height", 0) + 32)
    route = stats.get("route", [])
    for i in range(len(route) - 1):
        ax, ay = route[i][0], route[i][1]
        bx, by = route[i + 1][0], route[i + 1][1]
        for k in range(1, 5):
            t = k / 4
            targets[f"route{i}_{k}"] = (ax + (bx - ax) * t, ay + (by - ay) * t, 32)
except Exception as e:
    print("stats skipped", e)

# bounds
xs = [v.x for v in bsp.vertexes]; ys = [v.y for v in bsp.vertexes]; zs = [v.z for v in bsp.vertexes]
lo = (int(min(xs)) - step, int(min(ys)) - step, int(min(zs)) - step)
hi = (int(max(xs)) + step, int(max(ys)) + step, int(max(zs)) + step)

def cell(p):
    return (int(p[0] // step), int(p[1] // step), int(p[2] // step))

def center(c):
    return (c[0] * step + step / 2, c[1] * step + step / 2, c[2] * step + step / 2)

def open_cell(c):
    x, y, z = center(c)
    cont = contents_at(x, y, z)
    return cont != BSPContents.SOLID

sc = cell(start)
if not open_cell(sc):
    # find nearby open cell
    for dx in (-2,-1,0,1,2):
        for dy in (-2,-1,0,1,2):
            for dz in (0,1,2,3):
                c = (sc[0]+dx, sc[1]+dy, sc[2]+dz)
                if open_cell(c): sc = c; break
            else: continue
            break
        else: continue
        break

q = collections.deque([sc]); seen = {sc}
limit_lo = (cell((lo[0],lo[1],lo[2]))[0], cell((lo[0],lo[1],lo[2]))[1], cell((lo[0],lo[1],lo[2]))[2])
limit_hi = (cell((hi[0],hi[1],hi[2]))[0], cell((hi[0],hi[1],hi[2]))[1], cell((hi[0],hi[1],hi[2]))[2])
while q:
    c = q.popleft()
    for d in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
        n = (c[0]+d[0], c[1]+d[1], c[2]+d[2])
        if n in seen: continue
        if not (limit_lo[0] <= n[0] <= limit_hi[0] and limit_lo[1] <= n[1] <= limit_hi[1] and limit_lo[2] <= n[2] <= limit_hi[2]): continue
        if open_cell(n):
            seen.add(n); q.append(n)

print("start", start, "cells", len(seen))
for name, p in targets.items():
    c = cell(p)
    found = any((abs(v[0]-c[0])<=2 and abs(v[1]-c[1])<=2 and abs(v[2]-c[2])<=2) for v in seen)
    if not found:
        # nearest visited cell distance
        near = min(( (v[0]-c[0])**2 + (v[1]-c[1])**2 + (v[2]-c[2])**2 for v in seen), default=999999)
        print(name, "UNREACHABLE near", near)
    else:
        print(name, "REACHABLE")
