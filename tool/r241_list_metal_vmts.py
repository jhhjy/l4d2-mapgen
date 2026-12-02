# -*- coding: utf-8 -*-
"""R241：列出 VPK 内 metal/*.vmt，供走道钢构选材质。"""
from pathlib import Path
from srctools.filesys import VPK

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
fs = VPK(str(GAME / "left4dead2" / "pak01_dir.vpk"))
names = []
for fi in fs:
    n = fi.name
    if n.lower().startswith("materials/metal/") and n.lower().endswith(".vmt"):
        names.append(n)
for n in sorted(names):
    print(n)
print("TOTAL", len(names))
