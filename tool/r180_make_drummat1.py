# R180：油桶材质从金属(2)改成木材(1)，保留一条输出，验证是否金属碎片模型导致崩溃
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
SRC = ROOT / "maps" / "maze_route_test.vmf"
DST = ROOT / "maps" / "maze_drummat1.vmf"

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
if '"material" "2"' not in block:
    raise RuntimeError("油桶块里没找到 material 2")
text = text[:start] + block.replace('"material" "2"', '"material" "1"') + text[end:]
DST.write_text(text, encoding="utf-8")
print("written", DST)

for exe, arg in ((GAME / "bin" / "vbsp.exe", DST), (GAME / "bin" / "vrad.exe", DST.with_suffix(".bsp"))):
    cmd = [str(exe), "-game", str(GAME / "left4dead2"), str(arg)]
    print("RUN", " ".join(cmd))
    subprocess.run(cmd, check=True)
print("compiled", DST.with_suffix(".bsp"))
