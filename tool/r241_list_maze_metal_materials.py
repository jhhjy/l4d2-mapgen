# -*- coding: utf-8 -*-
"""R241：列出 maze_alone 全部 metal/* 材质使用频次，辅助挑选走道钢板/栏杆材质。

只读 VMF。
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from srctools import vmf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
doc = vmf.VMF.parse(ROOT / "maps" / "maze_alone.vmf")
counts = Counter()
for brush in doc.brushes:
    for mat in {str(side.mat) for side in brush.sides}:
        if mat.lower().startswith("metal/"):
            counts[mat] += 1
for name, n in counts.most_common():
    print(f"{n:4d}  {name}")
