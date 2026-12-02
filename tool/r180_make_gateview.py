# R180：把玩家出生点临时挪到第一道烧木闸前，便于实拍红桶/木闸并测试按 E 点火
import re
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
SRC = ROOT / "maps" / "maze_route_test.vmf"
DST = ROOT / "maps" / "maze_gateview.vmf"

text = SRC.read_text(encoding="utf-8", errors="replace")
idx = text.find('"classname" "info_player_start"')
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
if end < 0:
    raise RuntimeError("找不到 info_player_start 实体块结尾")
block = text[start:end]
block = re.sub(r'"origin"\s+"[^"]*"', '"origin" "1920.0 1040.0 32"', block)
text = text[:start] + block + text[end:]
DST.write_text(text, encoding="utf-8")
print("written", DST)

for exe, arg in ((GAME / "bin" / "vbsp.exe", DST), (GAME / "bin" / "vrad.exe", DST.with_suffix(".bsp"))):
    cmd = [str(exe), "-game", str(GAME / "left4dead2"), str(arg)]
    print("RUN", " ".join(cmd))
    subprocess.run(cmd, check=True)
print("compiled", DST.with_suffix(".bsp"))
