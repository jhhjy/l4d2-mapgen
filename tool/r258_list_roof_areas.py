# -*- coding: utf-8 -*-
"""列出 merge 后导出里屋顶/踏步附近的所有 NAV 面。"""
import re
from pathlib import Path

P = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r258_after_merge_nodup_export.txt")
text = P.read_text(encoding="utf-8", errors="ignore")


def brace_end(s, ob):
    depth = 0; q = False; esc = False
    for i in range(ob, len(s)):
        c = s[i]
        if q:
            if esc: esc = False
            elif c == "\\": esc = True
            elif c == '"': q = False
            continue
        if c == '"': q = True
        elif c == "{": depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0: return i + 1
    raise ValueError

areas = []
for m in re.finditer(r'\n\t"([0-9]+)"\n\t\{', text):
    aid = int(m.group(1))
    ob = text.index("{", m.start())
    e = brace_end(text, ob)
    b = text[m.start():e]
    def corner(tag):
        mm = re.search(rf'"{tag}"\s*\{{(.*?)\}}', b, re.S)
        if not mm: return None
        dd = dict(re.findall(r'"(x|y|z)"\s*"(-?[0-9.]+)"', mm.group(1)))
        return tuple(float(dd[k]) for k in "xyz")
    nw = corner("NorthWest"); ne = corner("NorthEast"); sw = corner("SouthWest"); se = corner("SouthEast")
    if not all((nw, ne, sw, se)): continue
    conns = {}
    for side in ("North", "East", "South", "West"):
        mm = re.search(rf'"{side}"\s*\{{(.*?)\}}', b, re.S)
        if mm:
            conns[side] = re.findall(r'"\d+"\s*"([0-9]+)"', mm.group(1))
    areas.append({"id": aid, "nw": nw, "ne": ne, "sw": sw, "se": se, "conns": conns})

sel = [a for a in areas if a["nw"][0] >= -3160 and a["ne"][0] <= -2980 and a["nw"][1] <= -180 and a["sw"][1] >= -345]
print("TOTAL", len(areas), "REGION", len(sel))
for a in sorted(sel, key=lambda q: (q["id"])):
    print(a["id"], "x", a["nw"][0], a["ne"][0], "y", a["nw"][1], a["sw"][1], "z", a["nw"][2], "conns", a["conns"])

