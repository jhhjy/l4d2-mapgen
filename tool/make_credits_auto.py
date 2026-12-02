"""自动验证 changelevel credits 是否有效：开图 1 秒后执行。"""
from srctools.math import Vec
from srctools.vmf import VMF, Entity, Output

vmf = VMF()
vmf.spawn["classname"] = "worldspawn"
vmf.spawn["skyname"] = "sky_l4d_c1_1_hdr"
WALL = "concrete/cinderwall02"
FLOOR = "concrete/concrete_floor_01"

def box(lo, hi, mat):
    vmf.add_brush(vmf.make_prism(Vec(*lo), Vec(*hi), mat))

box((-640, -640, -16), (640, 640, 0), FLOOR)
box((-640, -640, 0), (-624, 640, 256), WALL)
box((624, -640, 0), (640, 640, 256), WALL)
box((-640, -640, 0), (640, -624, 256), WALL)
box((-640, 624, 0), (640, 640, 256), WALL)
box((-640, -640, 256), (640, 640, 272), FLOOR)
vmf.create_ent("info_player_start", origin="0 0 32", angles="0 0 0")
vmf.create_ent("light", origin="0 0 220", _light="255 245 225 300", _distance="900")
cmd = vmf.create_ent("point_servercommand", targetname="credits_cmd", origin="0 0 16")
auto = Entity(vmf, {"classname": "logic_auto"}, outputs=[
    Output("OnMapSpawn", cmd, "Command", "changelevel credits", 1.0, comma_sep=True),
])
vmf.add_ent(auto)
vmf.export(open("maps/credits_auto.vmf", "w", encoding="utf8"))
print("credits_auto.vmf ok")
