# -*- coding: utf-8 -*-
import re
from pathlib import Path

text = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\maze_alone.vmf").read_text(encoding="utf-8", errors="ignore")
pat = r'"(On[^"]*)"\s+"(maze_hint_cmdommanday[^"]*)"'
print("count", len(re.findall(pat, text)))
for m in re.finditer(pat, text):
    print(repr(m.group(0))[:120])
    break
# test one literal
s = '"OnStartTouch" "maze_hint_cmdommanday [MAZE] GOAL: find 3 gas cans, then fuel the 3 generators in the plaza.3"'
print("literal", re.findall(pat, s))
