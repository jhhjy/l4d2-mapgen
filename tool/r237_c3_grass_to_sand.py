# -*- coding: utf-8 -*-
"""R237：把低海拔海岸草地顶面改成沙面，字节级替换保留换行。"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import r236_coast_grass_stats as g

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c3.vmf")
COORD = re.compile(r"\(([-0-9.]+) ([-0-9.]+) ([-0-9.]+)\)")
OLD = b'"material" "coord2map/island_grass"'
NEW = b'"material" "coord2map/island_sand"'


def main() -> None:
    """按海拔筛选并替换材质，保留原字节。"""
    data = VMF.read_bytes()
    text = data.decode("latin-1")
    changed = []
    for solid in g.parse_solids(text):
        if '"material" "coord2map/island_grass"' not in solid:
            continue
        pts = [tuple(map(float, m.groups())) for m in COORD.finditer(solid)]
        maxh = max(max(abs(x), abs(y)) for x, y, z in pts)
        zmax = max(z for _, _, z in pts)
        if maxh > 4000 and zmax < 120:
            changed.append(solid)
    print("CANDIDATES", len(changed))
    result = data
    for solid in changed:
        raw = solid.encode("latin-1")
        idx = raw.find(OLD)
        if idx < 0:
            raise SystemExit("未找到草材质")
        raw2 = raw[:idx] + NEW + raw[idx + len(OLD):]
        if raw not in result:
            raise SystemExit("定位失败")
        result = result.replace(raw, raw2, 1)
    VMF.write_bytes(result)
    print("bytes", len(result), "sha", hashlib.sha256(result).hexdigest().upper())


if __name__ == "__main__":
    main()

