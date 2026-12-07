# -*- coding: utf-8 -*-
"""R433：由 r431_vmf_audit.py 派生 maze_c1 的台面几何审计。

只改三处：VMF 路径、报告路径、DECK 期望框（按平台 halfWidth=384 推 x 为中心列 ±384）。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
src = ROOT / "tool" / "r431_vmf_audit.py"
dst = ROOT / "tool" / "r433_vmf_audit_c1.py"

with src.open("r", encoding="utf-8", newline="") as fh:
    text = fh.read()

pairs = [
    ('VMF = ROOT / "maps" / "maze_alone.vmf"', 'VMF = ROOT / "maps" / "maze_c1.vmf"'),
    ('OUT = ROOT / "reports" / "r431_maze_deck_audit.json"', 'OUT = ROOT / "reports" / "r433_maze_c1_deck_audit.json"'),
    ('DECK = (7 * CELL, 6 * CELL, 10 * CELL, 9 * CELL)   # x0, y0, x1, y1 = 1792,1536,2560,2304',
     'DECK = (5 * CELL, 6 * CELL, 8 * CELL, 9 * CELL)   # x0, y0, x1, y1 = 1280,1536,2048,2304（run=(6,5)->(6,9)，halfWidth=384）'),
]
for old, new in pairs:
    assert text.count(old) == 1, f"未命中：{old[:40]}"
    text = text.replace(old, new, 1)

dst.write_text(text, encoding="utf-8", newline="")
print("WROTE", dst, dst.stat().st_size)
