"""终点安全屋结束测试图：走进后半间安全屋应结束战役。"""
from srctools.math import Vec
from srctools.vmf import VMF, Entity, Output

vmf = VMF()
vmf.spawn["classname"] = "worldspawn"
vmf.spawn["skyname"] = "sky_l4d_c1_1_hdr"
WALL = "concrete/cinderwall02"
FLOOR = "concrete/concrete_floor_01"

def box(lo, hi, mat):
    vmf.add_brush(vmf.make_prism(Vec(*lo), Vec(*hi), mat))

# 房间 640 宽 x 1024 深；出生点在前半，终点区在后半
box((-640, -1024, -16), (640, 1024, 0), FLOOR)
box((-640, -1024, 0), (-624, 1024, 256), WALL)
box((624, -1024, 0), (640, 1024, 256), WALL)
box((-640, -1024, 0), (640, -1008, 256), WALL)
box((-640, 1008, 0), (640, 1024, 256), WALL)
box((-640, -1024, 256), (640, 1024, 272), FLOOR)

vmf.create_ent("game_text", message="END TEST V3 - 向前走进入终点", color="255 255 0", x="0.1", y="0.1", effect="2", channel="1", holdtime="10")
vmf.create_ent("info_player_start", origin="0 -700 32", angles="0 0 0")
for x, y in [(-300, -600), (300, -600), (-300, 0), (300, 0), (-300, 600), (300, 600)]:
    vmf.create_ent("light", origin=f"{x} {y} 220", _light="255 245 225 300", _distance="900")

# 终点安全屋触发区（后半间）
trigger = vmf.make_prism(Vec(-400, -400, 16), Vec(400, 900, 220), "TOOLS/TOOLSTRIGGER").solid
cmd = vmf.create_ent("point_servercommand", targetname="end_test_cmd", origin="0 600 16")
finale = vmf.create_ent("trigger_finale", targetname="end_test_finale", model="models/props/terror/hamradio.mdl", origin="0 600 16", type="2", StartDisabled="0", UseDelay="0", VersusTravelCompletion="0.2")
trig = Entity(vmf, {"classname": "trigger_multiple", "targetname": "end_test_trigger", "wait": "0", "spawnflags": "1"}, solids=[trigger], outputs=[
    Output("OnStartTouch", finale, "ForceFinaleStart", "", 0.0),
    Output("OnStartTouch", finale, "FinaleEscapeStarted", "", 1.0),
    Output("OnStartTouch", finale, "FinaleEscapeVehicleReadyForSurvivors", "", 2.0),
    Output("OnStartTouch", finale, "FinaleEscapeForceSurvivorPositions", "", 2.5),
    Output("OnStartTouch", finale, "FinaleEscapeFinished", "", 3.5),
])
vmf.add_ent(trig)

for i, (ox, oy) in enumerate([[-120, -120], [120, -120], [-120, 120], [120, 120]]):
    vmf.create_ent("info_survivor_position", origin=f"{ox} {oy} 32", angles="0 0 0", targetname=f"survivor_pos_{i}")
auto = Entity(vmf, {"classname": "logic_auto"}, outputs=[
    Output("OnMapSpawn", cmd, "Command", "sb_add", 1.0),
    Output("OnMapSpawn", cmd, "Command", "sb_add", 2.0),
    Output("OnMapSpawn", cmd, "Command", "sb_add", 3.0),
])
vmf.add_ent(auto)
vmf.export(open("maps/endtest_v5.vmf", "w", encoding="utf8"))
print("end_test.vmf ok")











