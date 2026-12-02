# -*- coding: utf-8 -*-
"""c3 终局链测试件：只改测试副本，不碰正式图。

做的事：
1. 把 FinaleRelay 的 StartDisabled 从 1 改成 0（让它能接收 Trigger）；
2. 临时追加 FinaleRelay.OnTrigger -> FinaleEnd.EndGame，
   用于把“边缘触发 -> relay -> 终局”整条链的结果直接打出来。

注意：这不是正式修复，输出文件只放在 _c3_fix_test 目录。
"""
from pathlib import Path
from srctools import Output
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
TEST_BSP = ROOT / "maps" / "campaign" / "_c3_fix_test" / "island_c3_fix.bsp"

bsp = BSP(TEST_BSP)
bsp.read()

relay = None
end = None
for ent in bsp.ents.entities:
    name = ent.get("targetname", "")
    if name == "FinaleRelay":
        relay = ent
    elif name == "FinaleEnd":
        end = ent

if relay is None or end is None:
    raise SystemExit("找不到 FinaleRelay / FinaleEnd")

relay["StartDisabled"] = "0"
# 先清掉同目标的旧测试输出，避免重复触发
relay.outputs[:] = [
    out for out in relay.outputs
    if not (out.target == "FinaleEnd" and out.input == "EndGame")
]
relay.outputs.append(Output("OnTrigger", "FinaleEnd", "EndGame", "", 0.0, times=1))

bsp.save(TEST_BSP)

print("relay StartDisabled=", relay["StartDisabled"])
print("relay outputs=", [(o.output, o.target, o.input, o.delay) for o in relay.outputs])
print("size=", TEST_BSP.stat().st_size)
