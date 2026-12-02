# 只读解析：列出 wheat_c1 两个走图检查点附近的笔刷实体与世界笔刷，定位贴脸灰墙来源。
import math
from srctools.vmf import VMF
from srctools import Vec

POINTS = [("p1", Vec(-1420.47, -3167.45, 581.0)), ("p2", Vec(3146.41, 1441.52, 581.0))]
R = 700.0

vmf = VMF.parse(r"..\maps\campaign\wheat_c1.vmf")


def bb_near(bb_min, bb_max, p):
    if bb_min.x > p.x + R or bb_max.x < p.x - R:
        return False
    if bb_min.y > p.y + R or bb_max.y < p.y - R:
        return False
    if bb_min.z > p.z + 450 or bb_max.z < p.z - 150:
        return False
    return True


def mats_of(solids):
    mats = set()
    for br in solids:
        for s in br.sides:
            mats.add(s.mat)
    return sorted(mats)


def dump(label, brs, p, max_dim=4500):
    for br in brs:
        bb_min, bb_max = br.get_bbox()
        if not bb_near(bb_min, bb_max, p):
            continue
        size = bb_max - bb_min
        if max(size.x, size.y) > max_dim:
            continue
        print(f"    {label} bbox {bb_min} .. {bb_max}  size {size}  mats {mats_of([br])}")


for name, p in POINTS:
    print(f"=== {name} ({p.x:.0f},{p.y:.0f}) world ===")
    dump("world", vmf.brushes, p)
    print(f"=== {name} brush entities ===")
    for ent in vmf.entities:
        cls = ent["classname"]
        if cls in ("func_detail", "func_brush", "func_wall", "func_illusionary"):
            dump(f"{cls}/{ent['id']}", ent.solids, p)
