# -*- coding: utf-8 -*-
"""第68轮修正：按大括号配对删除带 editor 子块的 brokenglass 静态实体。"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
BACKUP = ROOT / "maps" / "r68_brokenglass_backup2"
BACKUP.mkdir(parents=True, exist_ok=True)
MODEL = "models/brokenglass_piece.mdl"


def entity_spans(text: str):
    """返回所有 entity 块 (start, end) 的字符区间。"""
    spans = []
    for m in re.finditer(r"(?m)^entity\s*\{", text):
        i = text.find("{", m.start())
        depth = 0
        j = i
        while j < len(text):
            if text[j] == "{":
                depth += 1
            elif text[j] == "}":
                depth -= 1
                if depth == 0:
                    spans.append((m.start(), j + 1))
                    break
            j += 1
    return spans


for name in ["metro_c1", "metro_c2", "metro_c3"]:
    path = CAMPAIGN / f"{name}.vmf"
    shutil.copy2(path, BACKUP / f"{name}.vmf")
    text = path.read_text(encoding="utf-8", errors="ignore")
    drop = []
    for start, end in entity_spans(text):
        block = text[start:end]
        if '"classname" "prop_static"' in block and f'"{MODEL}"' in block:
            drop.append((start, end))
    for start, end in reversed(drop):
        text = text[:start] + text[end:]
    path.write_text(text, encoding="utf-8")
    print(f"{name}: removed={len(drop)}")
