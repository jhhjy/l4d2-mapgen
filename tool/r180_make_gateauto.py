# R180：在贴近闸门的出生点图上加自动按阀门，拍点火前/火中/烧穿后三张图
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
SRC = ROOT / "maps" / "maze_gateview.vmf"
DST = ROOT / "maps" / "maze_gateauto.vmf"

text = SRC.read_text(encoding="utf-8", errors="replace")
extra = '''
entity
{
    "id" "910"
    "classname" "logic_auto"
    "targetname" "gate_auto"
    "OnMapSpawn" "maze_wood_drum_0\x1bPress\x1b\x1b35\x1b-1"
}
'''
marker = "\ncameras\n{"
if marker not in text:
    raise RuntimeError("VMF 里找不到 cameras 段")
text = text.replace(marker, extra + marker, 1)
DST.write_text(text, encoding="utf-8")
print("written", DST)

for exe, arg in ((GAME / "bin" / "vbsp.exe", DST), (GAME / "bin" / "vrad.exe", DST.with_suffix(".bsp"))):
    cmd = [str(exe), "-game", str(GAME / "left4dead2"), str(arg)]
    print("RUN", " ".join(cmd))
    subprocess.run(cmd, check=True)
print("compiled", DST.with_suffix(".bsp"))
