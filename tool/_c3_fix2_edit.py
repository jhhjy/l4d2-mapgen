# -*- coding: utf-8 -*-
"""c3 终局候选修复测试件：只把 FinaleRelay 改成默认启用，不加临时输出。

正式图不动；输出 island_c3_fix2.bsp 只用于验证“边缘触发 -> relay -> TruckCheck -> EndGame”。
"""
from pathlib import Path
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "maps" / "campaign" / "island_c3.bsp"
DST = ROOT / "maps" / "campaign" / "_c3_fix_test" / "island_c3_fix2.bsp"

bsp = BSP(SRC)
bsp.read()

relay = None
for ent in bsp.ents.entities:
    if ent.get("targetname") == "FinaleRelay":
        relay = ent
        break
if relay is None:
    raise SystemExit("找不到 FinaleRelay")

relay["StartDisabled"] = "0"
bsp.save(DST)

print("relay StartDisabled=", relay["StartDisabled"])
print("outputs=", [(o.output, o.target, o.input) for o in relay.outputs])
print("size=", DST.stat().st_size)
