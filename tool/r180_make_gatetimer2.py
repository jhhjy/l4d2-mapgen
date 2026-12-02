# R180：不用 logic_auto；用 logic_timer 在 35 秒后自动按燃料阀，给点火前留镜头
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
SRC = ROOT / "maps" / "maze_gateview.vmf"
DST = ROOT / "maps" / "maze_gatetimer2.vmf"

text = SRC.read_text(encoding="utf-8", errors="replace")
extra = '''
entity
{
    "id" "921"
    "classname" "logic_timer"
    "targetname" "gate_auto_timer2"
    "StartDisabled" "0"
    "RefireTime" "35"
    "UseRandomTime" "0"
    "OnTimer" "maze_wood_drum_0\x1bPress\x1b\x1b0\x1b-1"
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
