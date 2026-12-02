# 临时诊断：列出城市 c1 路口附近的实体与模型。
import re
from pathlib import Path

t = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\skyscraper_c1.vmf").read_text(errors="ignore")
starts = [m.start() for m in re.finditer(r"^entity\s*\r?\n\{", t, re.M)]
for s in starts:
    b = t.find("{", s)
    d = 1
    i = b + 1
    while i < len(t) and d:
        if t[i] == "{":
            d += 1
        elif t[i] == "}":
            d -= 1
        i += 1
    blk = t[s:i]
    cm = re.search(r'"classname"\s*"([^"]+)"', blk)
    mm = re.search(r'"model"\s*"([^"]+)"', blk)
    om = re.search(r'"origin"\s*"([^"]+)"', blk)
    if not (cm and om):
        continue
    try:
        x, y, z = map(float, om.group(1).split())
    except ValueError:
        continue
    if 1700 <= x <= 2300 and 2200 <= y <= 2800:
        print(cm.group(1), mm.group(1) if mm else "-", om.group(1))
