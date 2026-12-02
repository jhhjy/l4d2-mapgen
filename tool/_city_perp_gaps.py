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

PAD = 240
START = (-3984, -3984)
DIR = (0.70710678, 0.70710678)
PERP = (-0.70710678, 0.70710678)

def inside(x, y):
    return any(b[0] - PAD <= x <= b[2] + PAD and b[1] - PAD <= y <= b[3] + PAD for b in builds)

def free_len(px, py, sx, sy):
    for i in range(0, 4001, 32):
        if inside(px + sx * i, py + sy * i):
            return i
    return 4000

for t in range(-3200, 3201, 200):
    px = START[0] + DIR[0] * t
    py = START[1] + DIR[1] * t
    l1 = free_len(px, py, PERP[0], PERP[1])
    l2 = free_len(px, py, -PERP[0], -PERP[1])
    if min(l1, l2) >= 900:
        print(f"t={t:5d} P=({px:7.0f},{py:7.0f}) left={l1:4d} right={l2:4d}")
