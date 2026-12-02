from pathlib import Path
from srctools import VMF, Keyvalues

p = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\skyscraper_c1.vmf")
v = VMF.parse(Keyvalues.parse(p.read_text()))
builds = []
for b in v.brushes:
    mats = " ".join(s.mat.lower() for s in b.sides)
    if any(m in mats for m in ("metalwall", "brick", "cinderwall", "urbanwall", "concrete_wall", "wood", "barn")):
        minv, maxv = b.get_bbox()
        builds.append((minv.x, minv.y, maxv.x, maxv.y))

STEP = 64
LO, HI = -5000, 5000
N = (HI - LO) // STEP
PAD = 180

def blocked_v(x):
    """竖直线 x 上，返回被建筑占用的 y 区间。"""
    spans = []
    for b in builds:
        if b[0] - PAD <= x <= b[2] + PAD:
            spans.append((b[1] - PAD, b[3] + PAD))
    return spans

def blocked_h(y):
    spans = []
    for b in builds:
        if b[1] - PAD <= y <= b[3] + PAD:
            spans.append((b[0] - PAD, b[2] + PAD))
    return spans

def free_runs(spans):
    spans = sorted(spans)
    runs = []
    cur = LO
    for a, b in spans:
        if a > cur:
            runs.append((cur, min(a, HI)))
        cur = max(cur, b)
    if cur < HI:
        runs.append((cur, HI))
    return [(a, b) for a, b in runs if b - a >= 800]

for x in range(-4000, 4001, 500):
    runs = free_runs(blocked_v(x))
    if any(b - a >= 1800 for a, b in runs):
        print("V", x, runs)
print("---")
for y in range(-4000, 4001, 500):
    runs = free_runs(blocked_h(y))
    if any(b - a >= 1800 for a, b in runs):
        print("H", y, runs)
