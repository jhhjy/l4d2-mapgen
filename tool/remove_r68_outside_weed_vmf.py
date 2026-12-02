# -*- coding: utf-8 -*-
"""从 VMF 文本中整块删除地图外杂草实体（含 entity 关键字）。"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
BACKUP = ROOT / "maps" / "r68_weed_backup_vmf"
BACKUP.mkdir(parents=True, exist_ok=True)

for name in ["maze_alone", "maze_c2", "maze_c3"]:
    path = CAMPAIGN / f"{name}.vmf"
    shutil.copy2(path, BACKUP / f"{name}.vmf")
    text = path.read_text(encoding="utf-8", errors="ignore")
    drop = []
    for m in re.finditer(r"entity\s*\{[^{}]*\}", text, re.S):
        block = m.group(0)
        if ('"classname" "prop_static"' in block and "weed_clump01.mdl" in block
                and re.search(r'"origin"\s+"1920\.00 1920\.00 32\.00"', block)):
            drop.append(m.span())
    for start, end in reversed(drop):
        text = text[:start] + text[end:]
    path.write_text(text, encoding="utf-8")
    print(f"{name}: vmf removed={len(drop)}")
