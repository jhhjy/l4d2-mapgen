# R180：给测试图加固定观察相机与自动按阀门逻辑，验证点火/计时/烧穿整条链路
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
SRC = ROOT / "maps" / "maze_route_test.vmf"
DST = ROOT / "maps" / "maze_gatecam.vmf"

text = SRC.read_text(encoding="utf-8", errors="replace")
extra = '''
entity
{
    "id" "900"
    "classname" "info_target"
    "targetname" "gate_look"
    "origin" "1920.0 1150.0 60"
}
entity
{
    "id" "901"
    "classname" "point_viewcontrol"
    "targetname" "gate_cam"
    "target" "gate_look"
    "origin" "1920.0 1010.0 190"
    "angles" "20 90 0"
    "spawnflags" "8"
    "wait" "-1"
    "fov" "90"
}
entity
{
    "id" "902"
    "classname" "logic_auto"
    "targetname" "gate_auto"
    "OnMapSpawn" "gate_cam\x1bEnable\x1b\x1b1\x1b-1"
    "OnMapSpawn" "maze_wood_drum_0\x1bPress\x1b\x1b12\x1b-1"
}
'''
text = text.rstrip() + "\n" + extra
DST.write_text(text, encoding="utf-8")
print("written", DST)

for exe, arg in ((GAME / "bin" / "vbsp.exe", DST), (GAME / "bin" / "vrad.exe", DST.with_suffix(".bsp"))):
    cmd = [str(exe), "-game", str(GAME / "left4dead2"), str(arg)]
    print("RUN", " ".join(cmd))
    subprocess.run(cmd, check=True)
print("compiled", DST.with_suffix(".bsp"))
