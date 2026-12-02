# -*- coding: utf-8 -*-
"""移除迷宫三张图在 (1920,1920,32) 的地图外杂草静态道具。"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
BACKUP = MAPS / "r68_weed_backup"
BACKUP.mkdir(parents=True, exist_ok=True)

for name in ["maze_alone", "maze_c2", "maze_c3"]:
    bsp_path = MAPS / f"{name}.bsp"
    shutil.copy2(bsp_path, BACKUP / f"{name}.bsp")
    bsp = BSP(bsp_path)
    keep = []
    removed = 0
    for p in bsp.props:
        if p.model.endswith("weed_clump01.mdl") and abs(p.origin[0] - 1920) < 1 and abs(p.origin[1] - 1920) < 1:
            removed += 1
            continue
        keep.append(p)
    bsp.props[:] = keep
    bsp.save()
    print(f"{name}: bsp removed={removed} now={len(bsp.props)}")

    vmf_path = CAMPAIGN / f"{name}.vmf"
    text = vmf_path.read_text(encoding="utf-8", errors="ignore")
    if not (BACKUP / f"{name}.vmf").exists():
        shutil.copy2(vmf_path, BACKUP / f"{name}.vmf")
    blocks = list(re.finditer(r"\{[^{}]*\}", text, re.S))
    drop = []
    for m in blocks:
        block = m.group(0)
        if ('"classname" "prop_static"' in block and "weed_clump01.mdl" in block
                and re.search(r'"origin"\s+"1920\.00 1920\.00 32\.00"', block)):
            drop.append(m.span())
    for start, end in reversed(drop):
        text = text[:start] + text[end:]
    vmf_path.write_text(text, encoding="utf-8")
    print(f"{name}: vmf removed={len(drop)}")
