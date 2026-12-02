# -*- coding: utf-8 -*-
"""筛选旧 NAV 文本中门洞附近 z380..430 的面，供 R264 只读对照。"""
import re
from pathlib import Path

TXT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\skyscraper_c2_nav.txt")
text = TXT.read_text(encoding="utf-8", errors="ignore")
blocks = re.split(r"NAV AREA\n--------\n", text)[1:]
for block in blocks:
    m = re.search(r"Center Position: ([-\d.]+), ([-\d.]+), ([-\d.]+)", block)
    if not m:
        continue
    x, y, z = map(float, m.groups())
    if -3130 <= x <= -3040 and -340 <= y <= -200 and 380 <= z <= 430:
        n = re.search(
            r"North Connection Count: (\d+)\nEast Connection Count: (\d+)\n"
            r"South Connection Count: (\d+)\nWest Connection Count: (\d+)",
            block,
        )
        print(round(x, 2), round(y, 2), round(z, 2), n.groups() if n else None)
