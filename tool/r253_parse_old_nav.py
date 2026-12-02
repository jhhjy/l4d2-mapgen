# -*- coding: utf-8 -*-
"""R253：解析旧版 maze_alone_nav.txt 的楼梯/走道导航面，只读。"""
from __future__ import annotations

import json
import re
from pathlib import Path

TXT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\_maze_backup_20261124\maze_alone_nav.txt")
OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r253_old_nav_stairs.json")


def main() -> int:
    text = TXT.read_text(encoding="utf-8", errors="ignore")
    blocks = text.split("NAV AREA")[1:]
    areas = []
    for b in blocks:
        m = re.search(r"Center Position:\s*(-?[0-9.]+),\s*(-?[0-9.]+),\s*(-?[0-9.]+)", b)
        if not m:
            continue
        x, y, z = map(float, m.groups())
        def cnt(name: str) -> int:
            mm = re.search(rf"{name} Connection Count:\s*(\d+)", b)
            return int(mm.group(1)) if mm else 0
        flags = re.search(r"Base Attribute Flags:\s*(0x[0-9A-Fa-f]+)", b)
        areas.append({
            "x": x, "y": y, "z": z,
            "n": cnt("North"), "e": cnt("East"), "s": cnt("South"), "w": cnt("West"),
            "flags": flags.group(1) if flags else "",
        })

    # 楼梯区域 x 2050..2200 / y 1450..2100 / z 0..220
    stair = [a for a in areas if 2050 <= a["x"] <= 2200 and 1450 <= a["y"] <= 2100 and 0 < a["z"] <= 220]
    # 低区 x 2200..2350 / y 1450..1700 / z <= 15
    low = [a for a in areas if 2200 <= a["x"] <= 2350 and 1450 <= a["y"] <= 1700 and a["z"] <= 15]
    # 走道板 x 2100..2190 / y 1780..2060 / z 180..200
    deck = [a for a in areas if 2100 <= a["x"] <= 2190 and 1780 <= a["y"] <= 2060 and 180 <= a["z"] <= 200]

    result = {
        "nav_txt": str(TXT),
        "num_areas": len(areas),
        "stair_areas": stair,
        "low_areas": low,
        "deck_areas": deck,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"num_areas": len(areas), "stair": len(stair), "low": len(low), "deck": len(deck)}, ensure_ascii=False))
    print("STAIR", json.dumps(stair, ensure_ascii=False))
    print("LOW", json.dumps(low, ensure_ascii=False))
    print("DECK", json.dumps(deck, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
