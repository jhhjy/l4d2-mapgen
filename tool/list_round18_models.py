# -*- coding: utf-8 -*-
"""只读：在 pak01_dir.vpk 里查模型路径关键词，给第十八批选型。"""
from pathlib import Path
from srctools.filesys import VPK

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VPK_PATH = GAME / "left4dead2" / "pak01_dir.vpk"
fs = VPK(str(VPK_PATH))
keys = ["vending", "bench", "phone", "newspaper", "trash", "ashtray", "planter", "bucket", "gascan", "tire", "dumpster"]
names = []
for fi in fs:
    name = fi.name.lower()
    if name.endswith(".mdl") and any(k in name for k in keys):
        names.append(fi.name)
for n in sorted(names):
    print(n)
print("TOTAL", len(names))
