# R180：保留油桶实体、删除它的 OnBreak 输出，隔离“实体几何”和“输出连线”
import re
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
SRC = ROOT / "maps" / "maze_route_test.vmf"
DST = ROOT / "maps" / "maze_drumnout.vmf"

text = SRC.read_text(encoding="utf-8", errors="replace")
# 只删除 OnBreak 这一行；保留油桶 func_breakable 和所有其他实体。
text = re.sub(r'^\s*"OnBreak"\s+"[^"\n]*"\s*\n', "", text, flags=re.M)
DST.write_text(text, encoding="utf-8")
print("written", DST)

for exe, arg in ((GAME / "bin" / "vbsp.exe", DST), (GAME / "bin" / "vrad.exe", DST.with_suffix(".bsp"))):
    cmd = [str(exe), "-game", str(GAME / "left4dead2"), str(arg)]
    print("RUN", " ".join(cmd))
    subprocess.run(cmd, check=True)
print("compiled", DST.with_suffix(".bsp"))
