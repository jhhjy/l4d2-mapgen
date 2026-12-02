# -*- coding: utf-8 -*-
"""R233 只读：在 pak01_dir.vpk 中筛乡村/排水/电线类模型。"""
from pathlib import Path
from srctools.vpk import VPK
vpk = VPK(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk")
keys = ("puddle","drain","culvert","pole","wire","pipe","pump","irrig","well","windmill","silo","tractor","wagon","hay","grate","manhole","utility")
rows = []
for n in vpk.filenames():
    low = n.lower()
    if low.startswith("models/") and low.endswith(".mdl") and any(k in low for k in keys):
        rows.append(n)
for n in sorted(rows):
    print(n)
print("COUNT", len(rows))
