# R180：只保留油桶的一条 OnBreak 输出，逐条隔离崩溃源
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
SRC = ROOT / "maps" / "maze_route_test.vmf"
DST = ROOT / "maps" / "maze_drumonly.vmf"
ONLY = os.environ.get("ONLY", "fire_a")
NEEDLE = {
    "fire_a": "maze_wood_fire_0a",
    "fire_b": "maze_wood_fire_0b",
    "pop": "maze_wood_drum_pop_0",
    "timer": "maze_wood_timer_0",
    "cmd": "maze_gate_cmd",
}[ONLY]

text = SRC.read_text(encoding="utf-8", errors="replace")
lines = text.splitlines()
kept = []
for line in lines:
    if line.strip().startswith('"OnBreak"') and NEEDLE not in line:
        continue
    kept.append(line)
text = "\n".join(kept) + "\n"
DST.write_text(text, encoding="utf-8")
print("written", DST, "only", ONLY)

for exe, arg in ((GAME / "bin" / "vbsp.exe", DST), (GAME / "bin" / "vrad.exe", DST.with_suffix(".bsp"))):
    cmd = [str(exe), "-game", str(GAME / "left4dead2"), str(arg)]
    print("RUN", " ".join(cmd))
    subprocess.run(cmd, check=True)
print("compiled", DST.with_suffix(".bsp"))
