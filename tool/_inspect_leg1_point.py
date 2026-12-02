# 只读解析：按走图真实落点 (-1451,-3189,581) 查周边 260u、z 450~700 的所有笔刷与道具，
# 找出仍显示白色铺装的那个对象。
from srctools.vmf import VMF
from srctools import Vec

P = Vec(-1451.0, -3189.0, 581.0)
vmf = VMF.parse(r"..\maps\campaign\wheat_c1.vmf")


def mats_of(br):
    """返回笔刷所有面的材质集合。"""
    return sorted({s.mat for s in br.sides})


def near(br):
    """bbox 是否与落点周围 260u、z 450~700 的盒子相交。"""
    bb_min, bb_max = br.get_bbox()
    return not (
        bb_max.x < P.x - 260 or bb_min.x > P.x + 260
        or bb_max.y < P.y - 260 or bb_min.y > P.y + 260
        or bb_max.z < 450 or bb_min.z > 700
    )


print("=== world ===")
for br in vmf.spawn.solids:
    if near(br):
        print(f"bbox {br.get_bbox()[0]} .. {br.get_bbox()[1]} mats {mats_of(br)}")

print("=== entities ===")
for ent in vmf.entities:
    for br in ent.solids:
        if near(br):
            print(f"{ent['classname']}/{ent['id']} bbox {br.get_bbox()[0]} .. {br.get_bbox()[1]} mats {mats_of(br)}")

print("=== props ===")
for ent in vmf.entities:
    if ent["classname"] not in ("prop_static", "prop_dynamic", "prop_physics"):
        continue
    origin = str(ent["origin"]).split()
    if len(origin) < 3:
        continue
    x, y = float(origin[0]), float(origin[1])
    d = ((x - P.x) ** 2 + (y - P.y) ** 2) ** 0.5
    if d < 260:
        print(f"d={d:.0f} {ent['classname']} {ent['model']} origin={ent['origin']}")
