# -*- coding: utf-8 -*-
"""第40轮：地铁图的柏树根（swamp_rockcypress）全部删除。
原因：把根块换成石头后，位于地图边缘的石头包围盒越界，vbsp 报 prop_static leaked，
vvis 直接失败、PVS 变空。地铁里这些根块本来就不该出现，直接清掉最稳。
"""
from pathlib import Path
import re

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
for name in ["metro_c1", "metro_c2", "metro_c3"]:
    p = WS / "maps" / "campaign" / f"{name}.vmf"
    text = p.read_text(encoding="utf-8", errors="ignore")
    ent_re = re.compile(r"entity\s*\{[\s\S]*?\n\}")
    removed = 0
    def repl(m):
        global removed
        e = m.group(0)
        if re.search(r'"model"\s+"[^"]*swamp_rockcypress[^"]*"', e, re.I):
            removed += 1
            return ""
        return e
    new_text = ent_re.sub(repl, text)
    # 清掉连续空行，保持可读
    new_text = re.sub(r"\n{3,}", "\n\n", new_text)
    p.write_text(new_text, encoding="utf-8")
    print(f"{name}: removed {removed} cypress-root props")
