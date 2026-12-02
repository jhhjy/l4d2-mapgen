# -*- coding: utf-8 -*-
"""第68轮：删除地铁 VMF 里 BSP 中不存在的 brokenglass_piece 静态实体。"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
BACKUP = ROOT / "maps" / "r68_brokenglass_backup"
BACKUP.mkdir(parents=True, exist_ok=True)

MODEL = "models/brokenglass_piece.mdl"
for name in ["metro_c1", "metro_c2", "metro_c3"]:
    path = CAMPAIGN / f"{name}.vmf"
    shutil.copy2(path, BACKUP / f"{name}.vmf")
    text = path.read_text(encoding="utf-8", errors="ignore")
    drop = []
    for m in re.finditer(r"entity\s*\{[^{}]*\}", text, re.S):
        block = m.group(0)
        if '"classname" "prop_static"' in block and f'"{MODEL}"' in block:
            drop.append(m.span())
    for start, end in reversed(drop):
        text = text[:start] + text[end:]
    path.write_text(text, encoding="utf-8")
    print(f"{name}: removed={len(drop)}")
