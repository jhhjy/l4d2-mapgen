# 只读解析：列出 p1 周围 600u、z 420~700 内所有世界/实体笔刷的材质与 bbox，
# 定位玩家脚边那块白色铺装到底是哪一类 concrete，不再只盯 blacktop。
from srctools.vmf import VMF
from srctools import Vec

P = Vec(-1420.47, -3167.45, 581.0)
vmf = VMF.parse(r"..\maps\campaign\wheat_c1.vmf")


def mats_of(br):
    """返回笔刷所有面的材质集合。"""
    return sorted({s.mat for s in br.sides})


def hit(br):
    """bbox 是否与 p1 周围 600u、z 420~700 的盒子相交。"""
    bb_min, bb_max = br.get_bbox()
    return not (
        bb_max.x < P.x - 600 or bb_min.x > P.x + 600
        or bb_max.y < P.y - 600 or bb_min.y > P.y + 600
        or bb_max.z < 420 or bb_min.z > 700
    )


print("=== world ===")
for br in vmf.spawn.solids:
    if hit(br):
        print(f"bbox {br.get_bbox()[0]} .. {br.get_bbox()[1]} mats {mats_of(br)}")

print("=== entities ===")
for ent in vmf.entities:
    for br in ent.solids:
        if hit(br):
            print(f"{ent['classname']}/{ent['id']} bbox {br.get_bbox()[0]} .. {br.get_bbox()[1]} mats {mats_of(br)}")
