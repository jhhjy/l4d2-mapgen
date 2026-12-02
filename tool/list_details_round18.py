# -*- coding: utf-8 -*-
"""只读：列出指定地图里 targetname 含 detail 的实体与 origin。"""
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FILES = [
    ROOT / "maps/campaign/metro_c1.vmf",
    ROOT / "maps/campaign/metro_c2.vmf",
    ROOT / "maps/campaign/metro_c3.vmf",
    ROOT / "maps/maze_alone.vmf",
    ROOT / "maps/campaign/island_c1.vmf",
    ROOT / "maps/campaign/island_c2.vmf",
    ROOT / "maps/campaign/island_c3.vmf",
]
for p in FILES:
    text = p.read_text(encoding="utf-8", errors="replace")
    print(f"\n=== {p.name} ===")
    for m in re.finditer(r"\{[^{}]*\"targetname\" \"([^\"]*detail[^\"]*)\"[^{}]*\}", text, re.S):
        block = m.group(0)
        kv = dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', block))
        print(f"{kv.get('targetname')} | {kv.get('model')} | {kv.get('origin')} | yaw {kv.get('angles')}")
