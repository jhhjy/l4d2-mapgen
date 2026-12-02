# -*- coding: utf-8 -*-
"""R239：只读统计两张候选图的材质、实体与静态道具，帮助选出唯一改动。"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ["metro_c2", "skyscraper_c1"]
MAT_RE = re.compile(r'"material"\s+"([^"]+)"')
CLASS_RE = re.compile(r'"classname"\s+"([^"]+)"')
MODEL_RE = re.compile(r'"model"\s+"([^"]+)"')


def blocks(text: str, kind: str):
    """提取指定类型的顶层块；只用于统计，不做几何修改。"""
    for m in re.finditer(rf"(?m)^[ \t]*{kind}[ \t]*\n[ \t]*\{{", text):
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


for name in MAPS:
    path = ROOT / "maps" / "campaign" / f"{name}.vmf"
    text = path.read_text(encoding="utf-8", errors="ignore")
    mats = Counter(m.group(1) for m in MAT_RE.finditer(text))
    classes = Counter(b.group(1) for m in CLASS_RE.finditer(text) for b in [m])
    print(f"\n== {name} == vmf={path.stat().st_size:,} B materials={len(mats)} sides={sum(mats.values()):,}")
    print("  实体类型 Top12:")
    for cls, n in classes.most_common(12):
        print(f"    {n:5d} {cls}")
    print("  材质 Top18:")
    for mat, n in mats.most_common(18):
        print(f"    {n:5d} {mat}")
    # 只列可能和站台边缘/街道湿面有关的材质名，避免整份清单干扰判断。
    keys = [m for m in mats if any(k in m.lower() for k in ("platform", "tactile", "yellow", "road", "street", "asphalt", "sidewalk", "curb", "puddle", "wet", "water"))]
    print("  相关材质:", sorted(keys))
