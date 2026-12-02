"""单人终点测试：空房间 + 触发区，触发后直接进 credits。"""
from srctools.math import Vec
from srctools.vmf import VMF, Entity, Output

vmf = VMF()
vmf.spawn["classname"] = "worldspawn"
vmf.spawn["skyname"] = "sky_l4d_c1_1_hdr"
WALL = "concrete/cinderwall02"
FLOOR = "concrete/concrete_floor_01"

def box(lo, hi, mat):
    vmf.add_brush(vmf.make_prism(Vec(*lo), Vec(*hi), mat))

box((-640, -1024, -16), (640, 1024, 0), FLOOR)
box((-640, -1024, 0), (-624, 1024, 256), WALL)
box((624, -1024, 0), (640, 1024, 256), WALL)
box((-640, -1024, 0), (640, -1008, 256), WALL)
box((-640, 1008, 0), (640, 1024, 256), WALL)
box((-640, -1024, 256), (640, 1024, 272), FLOOR)

vmf.create_ent("info_player_start", origin="0 -700 32", angles="0 0 0")
for x, y in [(-300, -600), (300, -600), (-300, 0), (300, 0), (-300, 600), (300, 600)]:
    vmf.create_ent("light", origin=f"{x} {y} 220", _light="255 245 225 300", _distance="900")
vmf.create_ent("game_text", message="END TEST SOLO - 向前走", color="255 255 0", x="0.1", y="0.1", effect="2", channel="1", holdtime="10")

cmd = vmf.create_ent("point_servercommand", targetname="solo_end_cmd", origin="0 600 16")
trig_solid = vmf.make_prism(Vec(-400, -400, 16), Vec(400, 900, 220), "TOOLS/TOOLSTRIGGER").solid
trig = Entity(vmf, {"classname": "trigger_multiple", "targetname": "solo_end_trigger", "wait": "0"}, solids=[trig_solid], outputs=[
    Output("OnStartTouch", cmd, "Command", "changelevel credits", 0.0, comma_sep=True),
])
vmf.add_ent(trig)
vmf.export(open("maps/endtest_solo.vmf", "w", encoding="utf8"))
print("endtest_solo.vmf ok")

