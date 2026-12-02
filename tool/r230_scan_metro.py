# -*- coding: utf-8 -*-
"""R230 只读扫描：列出 metro_c1 出生站台附近的地面/边沿 solid 包围盒。"""
from __future__ import annotations

import re
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c1.vmf")
PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')


def main() -> None:
    """打印与出生站台区域相交的 solid。"""
    src = VMF.read_text(encoding="utf-8", errors="ignore")
    rows = []
    for m in re.finditer(r"solid\s*\{", src):
        start = m.start()
        depth = 0
        end = len(src)
        for i in range(m.end() - 1, len(src)):
            if src[i] == "{":
                depth += 1
            elif src[i] == "}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        block = src[start:end]
        planes = PLANE_RE.findall(block)
        if len(planes) != 6:
            continue
        pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
        bb = (min(p[0] for p in pts), max(p[0] for p in pts),
              min(p[1] for p in pts), max(p[1] for p in pts),
              min(p[2] for p in pts), max(p[2] for p in pts))
        rows.append(bb)
    print("SOLIDS", len(rows), "REGEX", len(re.findall(r"solid\s*\{", src)))
    print("--- platform floors / edges ---")
    for r in rows:
        if -3200 <= r[0] <= -1900 and 3700 <= r[2] <= 4400 and -780 <= r[4] <= -720:
            print(r)
    print("--- floor tops near -746 ---")
    for r in rows:
        if -2800 <= r[0] <= -2100 and 3700 <= r[2] <= 4400 and -770 <= r[5] <= -730:
            print(r)
    print("--- roof candidates above spawn ---")
    for r in rows:
        if r[0] < -2244 and r[1] > -2644 and r[2] < 4226 and r[3] > 3826 and -620 <= r[4] <= -400:
            print(r)


if __name__ == "__main__":
    main()
