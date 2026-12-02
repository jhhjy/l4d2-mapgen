"""最小 nav 测试图：大平台 + 4 个出生点 + 地图内自动 nav 生成。"""
import subprocess
from pathlib import Path
from srctools.math import Vec
from srctools.vmf import VMF, Output

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
BIN = GAME / "bin"
L4D2 = GAME / "left4dead2"
OUT = Path("maps")
OUT.mkdir(exist_ok=True)

vmf = VMF()
vmf.spawn["classname"] = "worldspawn"
vmf.spawn["skyname"] = "sky_l4d_c1_1_hdr"
FLOOR = "concrete/concrete_floor_01"
WALL = "concrete/cinderwall02"
SKY = "Tools/toolsskybox"

def box(lo, hi, mat):
    vmf.add_brush(vmf.make_prism(Vec(*lo), Vec(*hi), mat))

# 4096×4096 平台
box((-2048, -2048, -32), (2048, 2048, 0), FLOOR)
box((-2100, -2100, 0), (-2048, 2100, 400), WALL)
box((2048, -2100, 0), (2100, 2100, 400), WALL)
box((-2100, -2100, 0), (2100, -2048, 400), WALL)
box((-2100, 2048, 0), (2100, 2100, 400), WALL)
box((-2100, -2100, 400), (2100, 2100, 456), SKY)

for ox, oy in [(-96, -96), (96, -96), (-96, 96), (96, 96)]:
    vmf.create_ent("info_player_start", origin=f"{ox} {oy} 64", angles="0 0 0")
    vmf.create_ent("info_survivor_position", origin=f"{ox} {oy} 64", angles="0 0 0")

vmf.create_ent("light_environment", origin="0 0 200", angles="0 0 0", _light="255 250 230 300", _ambient="160 170 190 200", pitch="-30")

# 地图内自动 nav
navcmd = vmf.create_ent("point_servercommand", targetname="navcmd")
auto = vmf.create_ent("logic_auto")
r1 = vmf.create_ent("logic_relay", targetname="r1", spawnflags="0")
r2 = vmf.create_ent("logic_relay", targetname="r2", spawnflags="0")
r3 = vmf.create_ent("logic_relay", targetname="r3", spawnflags="0")
auto.add_out(Output("OnMapSpawn", r1, "Trigger", "", 1))
r1.add_out(Output("OnTrigger", navcmd, "Command", "sv_cheats 1", 0))
r1.add_out(Output("OnTrigger", navcmd, "Command", "nav_generate", 10))
r1.add_out(Output("OnTrigger", r2, "Trigger", "", 45))
r2.add_out(Output("OnTrigger", navcmd, "Command", "nav_analyze", 0))
r2.add_out(Output("OnTrigger", r3, "Trigger", "", 15))
r3.add_out(Output("OnTrigger", navcmd, "Command", "nav_save", 0))

with open(OUT / "navtest.vmf", "w", encoding="utf8") as f:
    vmf.export(f)
subprocess.run([str(BIN / "vbsp.exe"), "-game", str(L4D2), "navtest.vmf"], cwd=OUT, check=True)
subprocess.run([str(BIN / "vrad.exe"), "-fast", "-both", "-game", str(L4D2), "navtest.bsp"], cwd=OUT, check=True)
print("navtest compiled")


