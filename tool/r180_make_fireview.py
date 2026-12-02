# R180：让两处 env_fire 开局即燃，拍“木闸还在烧”的静态镜头，用来检查火焰是否贴在木板上
import re
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
SRC = ROOT / "maps" / "maze_gateview.vmf"
DST = ROOT / "maps" / "maze_fireview.vmf"

text = SRC.read_text(encoding="utf-8", errors="replace")
for name in ("maze_wood_fire_0a", "maze_wood_fire_0b"):
    i = text.find('"targetname" "' + name + '"')
    start = text.rfind("entity", 0, i)
    end = text.find("\nentity", i)
    block = text[start:end]
    block = re.sub(r'"spawnflags"\s+"[^"]*"', '"spawnflags" "132"', block)  # Start On + Delete when out
    block = re.sub(r'"health"\s+"[^"]*"', '"health" "60"', block)
    text = text[:start] + block + text[end:]

# 把出生视角往右拧，尽量把木闸放进画面中心
idx = text.find('"classname" "info_player_start"')
start = text.rfind("{", 0, idx)
end = text.find("}", start)
block = text[start:end]
if '"angles"' in block:
    block = re.sub(r'"angles"\s+"[^"]*"', '"angles" "0 -57 0"', block)
else:
    block = block.replace('"origin"', '"angles" "0 -57 0"\n\t"origin"', 1)
text = text[:start] + block + text[end:]
DST.write_text(text, encoding="utf-8")
print("written", DST)

for exe, arg in ((GAME / "bin" / "vbsp.exe", DST), (GAME / "bin" / "vrad.exe", DST.with_suffix(".bsp"))):
    cmd = [str(exe), "-game", str(GAME / "left4dead2"), str(arg)]
    print("RUN", " ".join(cmd))
    subprocess.run(cmd, check=True)
print("compiled", DST.with_suffix(".bsp"))
