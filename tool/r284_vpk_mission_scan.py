# -*- coding: utf-8 -*-
"""R284 附查：确认 5 份 mission 是否也被打进战役 VPK（决定改名的连带面）。

只读，只列条目名与大小，不解包。
"""
from pathlib import Path
from srctools.vpk import VPK
import re

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
PROJ = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")

# 候选包：游戏侧与工程侧的战役包
packs = []
for base in (GAME, PROJ):
    for p in sorted(base.glob("*.vpk")):
        packs.append(p)
    for d in ("maps",):
        for p in sorted((base / d).glob("*.vpk")):
            packs.append(p)

seen = set()
for p in packs:
    key = str(p).lower()
    if key in seen:
        continue
    seen.add(key)
    try:
        pak = VPK(str(p))
        names = sorted(pak.filenames())
    except Exception as e:  # 包损坏或不是 VPK
        print(f"[SKIP] {p.name}: {e}")
        continue
    hits = [n for n in names if "mission" in n.lower()]
    print(f"--- {p}  条目 {len(names)}  大小 {p.stat().st_size} B")
    if hits:
        for n in hits:
            print(f"      {n}  {len(pak[n].read())} B")
    else:
        print("      (无 mission 条目)")
