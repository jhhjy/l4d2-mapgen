# R180：给已有木闸 func_breakable 挂一条 OnBreak 输出，验证 brush 实体输出是否普遍崩溃
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
SRC = ROOT / "maps" / "maze_drumnout.vmf"  # 这份已经是油桶无输出的安全版
DST = ROOT / "maps" / "maze_gateout.vmf"

text = SRC.read_text(encoding="utf-8", errors="replace")
idx = text.find('"targetname" "maze_wood_gate_0"')
start = text.rfind("{", 0, idx)
depth = 0
end = -1
for pos in range(start, len(text)):
    if text[pos] == "{":
        depth += 1
    elif text[pos] == "}":
        depth -= 1
        if depth == 0:
            end = pos
            break
line = '"OnBreak" "maze_gate_cmd\x1bCommand\x1bsay [MAZE] TEST GATE OUTPUT\x1b0\x1b-1"'
text = text[:end] + line + "\n" + text[end:]
DST.write_text(text, encoding="utf-8")
print("written", DST)

for exe, arg in ((GAME / "bin" / "vbsp.exe", DST), (GAME / "bin" / "vrad.exe", DST.with_suffix(".bsp"))):
    cmd = [str(exe), "-game", str(GAME / "left4dead2"), str(arg)]
    print("RUN", " ".join(cmd))
    subprocess.run(cmd, check=True)
print("compiled", DST.with_suffix(".bsp"))
