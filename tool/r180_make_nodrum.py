# R180：从 fireblast VMF 中移除油桶实体，生成无油桶对照图，用于隔离崩溃原因
import re
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
SRC = ROOT / "maps" / "maze_route_test.vmf"
DST = ROOT / "maps" / "maze_nodrum.vmf"

text = SRC.read_text(encoding="utf-8", errors="replace")


def drop_entity(block_text, targetname):
    """按 targetname 删除一个顶层 entity 块，按花括号深度找真正结尾。"""
    idx = block_text.find(f'"targetname" "{targetname}"')
    if idx < 0:
        return block_text
    start = block_text.rfind("{", 0, idx)
    if start < 0:
        raise RuntimeError(f"找不到实体块起始: {targetname}")
    # VMF 的实体块前一行是裸的 entity 关键字，删除时必须一并删掉，
    # 否则会留下没有花括号的 entity，vbsp 会报 unexpected symbol。
    ent_kw = block_text.rfind("\nentity", 0, start)
    if ent_kw >= 0:
        start = ent_kw + 1
    depth = 0
    end = -1
    for pos in range(start, len(block_text)):
        if block_text[pos] == "{":
            depth += 1
        elif block_text[pos] == "}":
            depth -= 1
            if depth == 0:
                end = pos
                break
    if end < 0:
        raise RuntimeError(f"找不到实体块结尾: {targetname}")
    return block_text[:start] + block_text[end + 1:]


text = drop_entity(text, "maze_wood_drum_0")
text = drop_entity(text, "maze_wood_drum_pop_0")
# 油桶没了，红色警示灯保留无妨；这里只清掉指向油桶的残留输出名。
text = re.sub(r'\n\s*"OnBreak"\s+"maze_wood_drum_0[^"\n]*"', "", text)
DST.write_text(text, encoding="utf-8")
print("written", DST)

for exe, arg in ((GAME / "bin" / "vbsp.exe", DST), (GAME / "bin" / "vrad.exe", DST.with_suffix(".bsp"))):
    cmd = [str(exe), "-game", str(GAME / "left4dead2"), str(arg)]
    print("RUN", " ".join(cmd))
    subprocess.run(cmd, check=True)
print("compiled", DST.with_suffix(".bsp"))
