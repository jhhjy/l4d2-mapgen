# 只读解析：找出 bbox 覆盖 p1/p2 的世界笔刷，以及所有 concrete/blacktop_ext_02 笔刷，
# 定位玩家脚边那块大水泥台到底是哪个 pass 生成的多大一个笔刷。
from srctools.vmf import VMF
from srctools import Vec

POINTS = [("p1", Vec(-1420.47, -3167.45, 581.0)), ("p2", Vec(3146.41, 1441.52, 581.0))]
vmf = VMF.parse(r"..\maps\campaign\wheat_c1.vmf")


def mats_of(br):
    """返回笔刷所有面的材质集合。"""
    return sorted({s.mat for s in br.sides})


def dump_world():
    """遍历世界笔刷，打印覆盖 p1/p2 的，以及所有 blacktop 材质的。"""
    for br in vmf.spawn.solids:
        bb_min, bb_max = br.get_bbox()
        mats = mats_of(br)
        hit = any(
            bb_min.x <= p.x <= bb_max.x and bb_min.y <= p.y <= bb_max.y
            and bb_min.z - 200 <= p.z <= bb_max.z + 200
            for _, p in POINTS
        )
        if hit or any("blacktop_ext_02" in m for m in mats):
            print(f"world brush bbox {bb_min} .. {bb_max} mats {mats} hit={hit}")


def dump_ents():
    """遍历所有实体笔刷，打印覆盖 p1/p2 的。"""
    for ent in vmf.entities:
        if ent["classname"] in ("func_detail", "func_brush", "func_wall", "func_illusionary"):
            continue
        for br in ent.solids:
            bb_min, bb_max = br.get_bbox()
            if any(
                bb_min.x <= p.x <= bb_max.x and bb_min.y <= p.y <= bb_max.y
                and bb_min.z - 200 <= p.z <= bb_max.z + 200
                for _, p in POINTS
            ):
                print(f"{ent['classname']}/{ent['id']} bbox {bb_min} .. {bb_max} mats {mats_of(br)}")


print("=== world ===")
dump_world()
print("=== entities ===")
dump_ents()
