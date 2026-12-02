# -*- coding: utf-8 -*-
"""对比旧/新 BSP 的 ENTITIES 文本，检查 round38/39 细节是否丢失。"""
from pathlib import Path
import struct, re, json

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BK = WS / "maps/_all_details_round40_backup_20261125"
MAPS = ["skyscraper_c1", "skyscraper_c2", "skyscraper_c3", "island_c1", "island_c2", "island_c3", "wheat_c1", "metro_c1", "metro_c2", "metro_c3"]

for name in MAPS:
    for tag, path in [("old", BK / f"{name}.bsp"), ("new", WS / f"maps/campaign/{name}.bsp")]:
        if not path.exists():
            continue
        b = path.read_bytes()
        o, l, v, cc = struct.unpack_from("<iiii", b, 12)
        text = b[o:o+l].decode("utf-8", "ignore")
        targets = re.findall(r'"targetname"\s+"([^"]+)"', text)
        detail = [t for t in targets if re.search(r"detail|r3[89]|r40", t, re.I)]
        print(f"{name:14s} {tag} len={l:6d} targets={len(targets):4d} detail={len(detail):3d} old_tree={text.count('old_tree'):2d} cypress={text.count('swamp_rockcypress'):2d}")
        if detail:
            print("  " + ", ".join(detail[:8]))
