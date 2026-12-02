# -*- coding: utf-8 -*-
"""第41轮：海岛海面材质与偏枯大柏树替换。
- 把 func_water 的 `dev/ocean`（黑海面）换成会反射天空的 `liquids/water_c5m4_flow`
- 把 `swamp_cypress_large01` 换成阔叶 `tree_city01`
用法：python beautify_island_round41.py [--apply]
"""
import re
import sys
from pathlib import Path

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ["island_c1", "island_c2", "island_c3"]
APPLY = "--apply" in sys.argv

# 实体级替换：只处理大柏树，避免误伤其它 cypress 模型
def swap_cypress(text: str) -> tuple[str, int]:
    changed = 0
    def repl(match: re.Match) -> str:
        nonlocal changed
        block = match.group(0)
        if "swamp_cypress_large01.mdl" not in block:
            return block
        block = block.replace("swamp_cypress_large01.mdl", "tree_city01.mdl")
        if re.search(r'"uniformscale"\s+"[^"]+"', block):
            block = re.sub(r'("uniformscale"\s+)"[^"]+"', r'\g<1>"0.55"', block, count=1)
        else:
            block = block.replace('"classname" "prop_static"',
                                  '"classname" "prop_static"\n\t"uniformscale" "0.55"', 1)
        changed += 1
        return block
    # VMF 顶层 entity 粗匹配
    text = re.sub(r"entity\s*\{[\s\S]*?\n\}", repl, text)
    return text, changed

for name in MAPS:
    path = WS / f"maps/campaign/{name}.vmf"
    text = path.read_text(encoding="utf-8", errors="ignore")
    ocean = text.count('"material" "dev/ocean"')
    text2 = text.replace('"material" "dev/ocean"', '"material" "liquids/water_c5m4_flow"')
    text2, cyp = swap_cypress(text2)
    print(f"{name}: ocean_sides={ocean} cypress_large={cyp}")
    if APPLY and (ocean or cyp):
        path.write_text(text2, encoding="utf-8", newline="")
        print("  已写回")
print("apply=", APPLY)
