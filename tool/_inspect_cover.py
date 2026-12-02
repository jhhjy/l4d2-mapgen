# 只读解析：找出 bbox 覆盖 p1/p2 的所有笔刷实体（不限尺寸），避免漏掉超大 func_detail。
import math
from srctools.vmf import VMF
from srctools import Vec

POINTS = [("p1", Vec(-1420.47, -3167.45, 581.0)), ("p2", Vec(3146.41, 1441.52, 581.0))]
vmf = VMF.parse(r"..\maps\campaign\wheat_c1.vmf")


def mats_of(solids):
    mats = set()
    for br in solids:
        for s in br.sides:
            mats.add(s.mat)
    return sorted(mats)


for name, p in POINTS:
    print(f"=== {name} ===")
    for ent in vmf.entities:
        cls = ent["classname"]
        if cls not in ("func_detail", "func_brush", "func_wall", "func_illusionary"):
            continue
        for br in ent.solids:
            bb_min, bb_max = br.get_bbox()
            # bbox 平面覆盖该点
            if not (bb_min.x <= p.x <= bb_max.x and bb_min.y <= p.y <= bb_max.y):
                continue
            if bb_max.z < p.z - 200 or bb_min.z > p.z + 600:
                continue
            print(f"  {cls}/{ent['id']} bbox {bb_min} .. {bb_max} mats {mats_of([br])}")
