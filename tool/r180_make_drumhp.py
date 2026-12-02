# R180：把油桶血量从 8 提高到 6000，只保留一条输出，验证低血量是否导致启动即崩
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
SRC = ROOT / "maps" / "maze_route_test.vmf"
DST = ROOT / "maps" / "maze_drumhp.vmf"

text = SRC.read_text(encoding="utf-8", errors="replace")
lines = []
for line in text.splitlines():
    if line.strip().startswith('"OnBreak"') and "maze_gate_cmd" not in line:
        continue
    lines.append(line)
text = "\n".join(lines) + "\n"
idx = text.find('"targetname" "maze_wood_drum_0"')
start = text.rfind("{", 0, idx)
end = text.find("}", idx)
block = text[start:end]
if '"health" "8"' not in block:
    raise RuntimeError("油桶块里没找到 health 8")
text = text[:start] + block.replace('"health" "8"', '"health" "6000"') + text[end:]
DST.write_text(text, encoding="utf-8")
print("written", DST)

for exe, arg in ((GAME / "bin" / "vbsp.exe", DST), (GAME / "bin" / "vrad.exe", DST.with_suffix(".bsp"))):
    cmd = [str(exe), "-game", str(GAME / "left4dead2"), str(arg)]
    print("RUN", " ".join(cmd))
    subprocess.run(cmd, check=True)
print("compiled", DST.with_suffix(".bsp"))
