# 说明：扫描 c2 VMF 中平面与实体坐标的最大绝对值，定位世界范围来源。
# -*- coding: utf-8 -*-
from __future__ import annotations

import re
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c2.vmf")


def main() -> None:
    """输出最大坐标及对应文本片段。"""
    data = VMF.read_text(encoding="utf-8", errors="ignore")
    planes = re.findall(r'"plane" "\(([^)]*)\) \(([^)]*)\) \(([^)]*)\)"', data)
    origins = re.findall(r'"origin" "([^"]+)"', data)
    coords = []
    for tri in planes:
        for p in tri:
            coords.extend(float(v) for v in p.split())
    for o in origins:
        coords.extend(float(v) for v in o.split())
    print("max_abs", max(abs(v) for v in coords))
    # 找出最大 x/y 所在行
    for line_no, line in enumerate(data.splitlines(), 1):
        for m in re.finditer(r'"plane" "\(([^)]*)\) \(([^)]*)\) \(([^)]*)\)"', line):
            for p in m.groups():
                vals = [float(v) for v in p.split()]
                if any(abs(v) > 8000 for v in vals):
                    print(line_no, line.strip()[:160])
                    break


if __name__ == "__main__":
    main()
