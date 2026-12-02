"""func_water 水体安全测试：小河 + 桥 + 玩家。"""
from srctools.math import Vec
from srctools.vmf import VMF, Entity

vmf = VMF()
vmf.spawn["classname"] = "worldspawn"
vmf.spawn["skyname"] = "sky_l4d_c1_1_hdr"
WALL = "concrete/cinderwall02"
FLOOR = "concrete/concrete_floor_01"
WATER = "liquids/water_milltown_m1"

def box(lo, hi, mat):
    vmf.add_brush(vmf.make_prism(Vec(*lo), Vec(*hi), mat))

# 大房间
box((-1200, -1200, -16), (1200, 1200, 0), FLOOR)
box((-1200, -1200, 0), (-1184, 1200, 256), WALL)
box((1184, -1200, 0), (1200, 1200, 256), WALL)
box((-1200, -1200, 0), (1200, -1184, 256), WALL)
box((-1200, 1184, 0), (1200, 1200, 256), WALL)
box((-1200, -1200, 256), (1200, 1200, 272), FLOOR)

# 河槽：中央下沉 64
box((-1000, -360, -72), (1000, 360, -64), FLOOR)
box((-1000, -360, -64), (-984, 360, 0), WALL)
box((984, -360, -64), (1000, 360, 0), WALL)
# 水面：func_water 笔刷
water = vmf.make_prism(Vec(-1000, -320, -48), Vec(1000, 320, -32), WATER).solid
vmf.add_ent(Entity(vmf, {"classname": "func_water", "targetname": "test_water", "spawnflags": "0"}, solids=[water]))

# 桥
box((-1000, -360, 96), (1000, -280, 112), FLOOR)
box((-1000, 280, 96), (1000, 360, 112), FLOOR)

vmf.create_ent("info_player_start", origin="0 -900 32", angles="0 0 0")
for x, y in [(-700, -700), (700, -700), (-700, 0), (700, 0)]:
    vmf.create_ent("light", origin=f"{x} {y} 220", _light="255 245 225 300", _distance="1000")

vmf.export(open("maps/water_test.vmf", "w", encoding="utf8"))
print("water_test.vmf ok")
