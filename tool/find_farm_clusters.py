# -*- coding: utf-8 -*-
"""统计农场样张栅栏聚落与麦田中心，给实拍选机位。"""
import json
import re
from collections import Counter
from pathlib import Path

vmf = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_aesthetic_probe200_20261124\wheat_clean200_20261124.vmf")
text = vmf.read_text(encoding="utf-8", errors="replace")
ents = re.findall(r"\{[^{}]*\}", text, re.S)
fences = []
fields = []
for e in ents:
    m = re.search(r'"origin"\s+"(-?[\d.]+) (-?[\d.]+) (-?[\d.]+)"', e)
    if not m:
        continue
    xyz = tuple(float(v) for v in m.groups())
    if "farm_fence" in e:
        fences.append(xyz)
    if "farm_field" in e:
        fields.append(xyz)
print("fences", len(fences))
c = Counter((round(x / 600) * 600, round(y / 600) * 600) for x, y, z in fences)
print("fence clusters:")
for k, v in c.most_common(8):
    print(k, v)
cf = Counter((round(x / 800) * 800, round(y / 800) * 800) for x, y, z in fields)
print("field clusters:")
for k, v in cf.most_common(8):
    print(k, v)
