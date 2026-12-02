# -*- coding: utf-8 -*-
"""从第40轮备份的地铁 VMF 中直接删除柏树根，不添加替代模型；保留其余全部道具。"""
from pathlib import Path
import re

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BK = WS / "maps" / "_all_details_round40_backup_20261125"
ENT = re.compile(r"entity\s*\{[\s\S]*?\n\}")

for name in ["metro_c1", "metro_c2", "metro_c3"]:
    src = (BK / f"{name}.vmf").read_text(encoding="utf-8", errors="ignore")
    removed = 0

    def repl(m):
        global removed
        e = m.group(0)
        if re.search(r'"model"\s+"[^"]*swamp_rockcypress[^"]*"', e, re.I):
            removed += 1
            return ""
        return e

    out = ENT.sub(repl, src)
    out = re.sub(r"\n{3,}", "\n\n", out)
    dst = WS / "maps" / "campaign" / f"{name}.vmf"
    dst.write_text(out, encoding="utf-8")
    print(f"{name}: removed {removed} cypress roots -> {dst.name}")
