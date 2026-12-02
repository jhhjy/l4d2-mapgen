# -*- coding: utf-8 -*-
"""按原始坐标删除地铁图里由 swamp_rockcypress 替换来的实体（避免误删原生盆栽）。"""
from pathlib import Path
import re

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BK = WS / "maps" / "_all_details_round40_backup_20261125"

for name in ["metro_c1", "metro_c2", "metro_c3"]:
    orig = (BK / f"{name}.vmf").read_text(encoding="utf-8", errors="ignore")
    edited_path = WS / "maps" / "campaign" / f"{name}.vmf"
    edited = edited_path.read_text(encoding="utf-8", errors="ignore")
    ent_re = re.compile(r"entity\s*\{[\s\S]*?\n\}")
    origins = set()
    for e in ent_re.findall(orig):
        if re.search(r'"model"\s+"[^"]*swamp_rockcypress[^"]*"', e, re.I):
            m = re.search(r'"origin"\s+"([^"]+)"', e)
            if m:
                origins.add(m.group(1))
    removed = 0
    def repl(m):
        global removed
        e = m.group(0)
        mo = re.search(r'"origin"\s+"([^"]+)"', e)
        if mo and mo.group(1) in origins and re.search(r'"model"\s+"models/props_foliage/(mall_bigleaves_plant0[12]|urban_bigplant01|urban_fern01|swamp_rock01|swamp_rock02)\.mdl"', e):
            removed += 1
            return ""
        return e
    new_text = ent_re.sub(repl, edited)
    new_text = re.sub(r"\n{3,}", "\n\n", new_text)
    edited_path.write_text(new_text, encoding="utf-8")
    print(f"{name}: original roots={len(origins)}, removed={removed}")
