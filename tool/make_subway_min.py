from srctools.math import Vec
from srctools.vmf import VMF

vmf = VMF()
vmf.spawn["classname"] = "worldspawn"
vmf.spawn["skyname"] = "sky_l4d_c1_1_hdr"
GROUND = "concrete/blacktop_ext_02"
HALL = "concrete/concrete_floor_01"
WALL = "concrete/cinderwall02"
NODRAW = "TOOLS/TOOLSNODRAW"

def box(lo, hi, mat):
    vmf.add_brush(vmf.make_prism(Vec(*lo), Vec(*hi), mat))

SX = 0
SY = 0
SH = 320
ZF, ZC = -768, -192
# 地面：围绕入口开洞
box((-2000, -2000, -16), (SX - SH, 2000, 0), GROUND)
box((SX + SH, -2000, -16), (2000, 2000, 0), GROUND)
box((SX - SH, -2000, -16), (SX + SH, SY - SH, 0), GROUND)
box((SX - SH, SY + SH, -16), (SX + SH, 2000, 0), GROUND)
# 站厅
box((SX - 1400, SY - 900, ZF - 32), (SX + 1400, SY + 900, ZF), HALL)
box((SX - 1400, SY - 900, ZF), (SX - 1368, SY + 900, ZC), WALL)
box((SX + 1368, SY - 900, ZF), (SX + 1400, SY + 900, ZC), WALL)
box((SX - 1400, SY - 900, ZF), (SX + 1400, SY - 868, ZC), WALL)
box((SX - 1400, SY + 868, ZF), (SX + 1400, SY + 900, ZC), WALL)
box((SX - 1400, SY - 900, ZC), (SX + 1400, SY + 900, ZC + 32), HALL)
# 入口竖井四周封到地面
box((SX - SH - 64, SY - SH - 64, ZC - 32), (SX - SH, SY + SH + 64, 0), WALL)
box((SX + SH, SY - SH - 64, ZC - 32), (SX + SH + 64, SY + SH + 64, 0), WALL)
box((SX - SH, SY - SH - 64, ZC - 32), (SX + SH, SY - SH, 0), WALL)
box((SX - SH, SY + SH, ZC - 32), (SX + SH, SY + SH + 64, 0), WALL)
# 楼梯
for i in range(12):
    zt = -i * 64
    box((SX - 160, SY - SH + i * 64, zt - 32), (SX + 160, SY - SH + (i + 1) * 64, zt), HALL)
# 外包壳
box((-2200, -2200, -1100), (2200, 2200, -1080), NODRAW)
box((-2200, -2200, 2400), (2200, 2200, 2420), NODRAW)
box((-2200, -2200, -1100), (-2180, 2200, 2420), NODRAW)
box((2180, -2200, -1100), (2200, 2200, 2420), NODRAW)
box((-2200, -2200, -1100), (2200, -2180, 2420), NODRAW)
box((-2200, 2180, -1100), (2200, 2200, 2420), NODRAW)

vmf.create_ent("info_player_start", origin="0 -1500 32", angles="0 0 0")
vmf.create_ent("light", origin="0 0 200", _light="255 255 255 300", _distance="1200")
with open("maps/subway_min.vmf", "w", encoding="utf8") as f:
    vmf.export(f)
print("written")
