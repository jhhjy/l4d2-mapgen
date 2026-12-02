"""人的尺度测试图 v2：开放式楼梯，不做封闭楼梯柱。"""
from srctools.math import Vec
from srctools.vmf import VMF, Entity

vmf = VMF()
vmf.spawn["classname"] = "worldspawn"
vmf.spawn["skyname"] = "sky_l4d_c1_1_hdr"
WALL = "concrete/cinderwall02"
FLOOR = "concrete/concrete_floor_01"

def box(lo, hi, mat):
    vmf.add_brush(vmf.make_prism(Vec(*lo), Vec(*hi), mat))

def dbox(lo, hi, mat):
    return vmf.make_prism(Vec(*lo), Vec(*hi), mat).solid

# 外壳
box((-816, -816, -16), (816, 816, 0), FLOOR)
box((-816, -816, 0), (-800, 816, 304), WALL)
box((800, -816, 0), (816, 816, 304), WALL)
box((-800, -816, 0), (800, -800, 304), WALL)
box((-800, 800, 0), (800, 816, 304), WALL)
box((-816, -816, 288), (816, 816, 304), FLOOR)

# 南墙 48x72 门洞
box((-800, 784, 0), (-36, 800, 288), WALL)
box((36, 784, 0), (800, 800, 288), WALL)
box((-36, 784, 112), (36, 800, 288), WALL)

# 二层楼板，东侧留开放楼梯洞 x500..700, y150..598
box((-800, -800, 144), (500, 800, 160), FLOOR)
box((700, -800, 144), (800, 800, 160), FLOOR)
box((500, -800, 144), (700, 150, 160), FLOOR)
box((500, 500, 144), (700, 800, 160), FLOOR)

# 开放式楼梯：两跑 + 平台，宽 128，8 高 16 深
steps = []
# 实心混凝土楼梯：踏板从地面做到本级别高度，外加细扶手
for i in range(18):
    y = 166 + i * 16
    top = (i + 1) * 8
    steps.append(dbox((508, y, 0), (620, y + 16, top), FLOOR))
vmf.add_ent(Entity(vmf, {"classname": "func_detail", "targetname": "stair_detail"}, solids=steps))

# 扶手立柱
for y in (150, 598):
    box((628, y - 8, 0), (636, y + 8, 145), WALL)

# 二层洞口护栏：细立柱 + 细顶横杆（洞口改到 y454，让楼梯顶端接楼板）
for x in (500, 700):
    box((x - 3, 150, 214), (x + 3, 500, 220), WALL)
    for y in range(150, 501, 96):
        box((x - 3, y - 3, 160), (x + 3, y + 3, 220), WALL)
# 楼梯顶端接楼板的小平台，封住最后空隙
box((500, 438, 144), (700, 500, 160), FLOOR)
# 玩家面向楼梯
vmf.create_ent("info_player_start", origin="-400 -400 32", angles="0 -20 0")
for x, y, z in [(-400, -400, 230), (0, 0, 230), (500, 300, 230), (500, 470, 230), (560, 200, 40), (560, 550, 40), (560, 300, 100), (600, 370, 250)]:
    vmf.create_ent("light", origin=f"{x} {y} {z}", _light="255 245 225 300", _distance="1200")
vmf.create_ent("light_environment", origin="0 0 260", angles="0 0 0", pitch="-35", _light="255 245 225 300", _ambient="110 120 140 300")
vmf.create_ent("env_fog_controller", origin="0 0 0", fogenable="1", fogcolor="90 95 105", fogstart="100", fogend="2000")

vmf.export(open("maps/stair_test.vmf", "w", encoding="utf8"))
print("stair_test v2 ok")










