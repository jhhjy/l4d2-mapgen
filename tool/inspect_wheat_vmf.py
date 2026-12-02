# -*- coding: utf-8 -*-
"""检查麦田 VMF 静态道具去重后的数量，解释回写差额。"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")


def entity_blocks(text):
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
                        yield text[m.start():i + 1]
                        break
            i += 1


def val(block, key):
    m = re.search(r'"' + key + r'"\s+"([^"]*)"', block)
    return m.group(1) if m else ""


for name in ["wheat_c1", "wheat_c2", "wheat_c3"]:
    text = (ROOT / "maps" / "campaign" / f"{name}.vmf").read_text(encoding="utf-8", errors="ignore")
    statics = []
    for block in entity_blocks(text):
        if val(block, "classname") != "prop_static":
            continue
        model = val(block, "model")
        origin = val(block, "origin")
        try:
            x, y, z = map(float, origin.split())
        except Exception:
            continue
        statics.append((model, round(x, 2), round(y, 2), round(z, 2)))
    unique = set(statics)
    bsp = BSP(ROOT / "maps" / "campaign" / f"{name}.bsp")
    bsp_keys = {(p.model, round(p.origin.x, 2), round(p.origin.y, 2), round(p.origin.z, 2)) for p in bsp.props}
    print(name, "vmf_static", len(statics), "unique", len(unique),
          "duplicates", len(statics) - len(unique), "bsp_unique", len(bsp_keys),
          "missing_unique", len(bsp_keys - unique), "extra_unique", len(unique - bsp_keys))
    print("  vmf models", Counter(m.split('/')[-1] for m in [s[0] for s in statics]))
    print("  bsp models", Counter(p.model.split('/')[-1] for p in bsp.props))
