# -*- coding: utf-8 -*-
"""第68轮：删除城市/海岛 VMF 中 BSP 不存在的无效 prop_static。

- models/props_de_prodigy/concretebags*.mdl：路径少了下划线，
  实际 VPK 路径是 models/props/de_prodigy/；
- models/brokenglass_piece.mdl：模型未编译 $staticprop，不能做静态道具。
这些实体当前 BSP 里没有，删除后 VMF 才能与 BSP 1:1。
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
BACKUP = ROOT / "maps" / "r68_invalid_props_backup"
BACKUP.mkdir(parents=True, exist_ok=True)

NAMES = ["skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
         "metro_c1", "metro_c2", "metro_c3",
         "island_c1", "island_c2", "island_c3"]
BAD = (
    "props_de_prodigy/concretebags",
    "brokenglass_piece",
    "props_junk/plasticcrate01a",
    "wood_pallet_01",
    "wood_pallet_debris_01",
    "generator_switch_01",
)


def entity_spans(text: str):
    for m in re.finditer(r"(?m)^[ \t]*entity[ \t]*\n[ \t]*\{", text):
        brace = text.find("{", m.start(), m.end())
        depth = 0
        i = brace
        in_string = False
        while i < len(text):
            ch = text[i]
            if ch == '"' and (i == 0 or text[i - 1] != "\\"):
                in_string = not in_string
            elif not in_string:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        yield m.start(), i + 1, text[m.start():i + 1]
                        break
            i += 1


def get_val(block: str, key: str):
    m = re.search(r'"' + re.escape(key) + r'"\s+"([^"]*)"', block)
    return m.group(1) if m else None


for name in NAMES:
    path = CAMPAIGN / f"{name}.vmf"
    shutil.copy2(path, BACKUP / f"{name}.vmf")
    text = path.read_text(encoding="utf-8", errors="ignore")
    drop = []
    for start, end, block in entity_spans(text):
        if get_val(block, "classname") != "prop_static":
            continue
        model = get_val(block, "model") or ""
        if any(b in model for b in BAD):
            drop.append((start, end))
    for start, end in reversed(drop):
        text = text[:start] + text[end:]
    path.write_text(text, encoding="utf-8")
    print(f"{name}: removed={len(drop)}")
