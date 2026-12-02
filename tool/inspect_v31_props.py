# 诊断 v31 返回路线在 (2460,4042) 被挡：列出附近实体。
import re
from pathlib import Path

from srctools.vmf import VMF

VMF_PATH = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_ascent.vmf")
PX, PY, PZ = 2460.0, 4042.0, 1562.0
R = 220.0

vmf = VMF.parse(VMF_PATH)
print("== entities near ==")
for ent in vmf.entities:
    origin = ent.get("origin", "")
    nums = re.findall(r"-?\d+(?:\.\d+)?", origin)
    if len(nums) >= 2:
        x, y = float(nums[0]), float(nums[1])
        if abs(x - PX) <= R and abs(y - PY) <= R:
            print(ent["classname"], "origin=", origin, "target=", ent.get("targetname", ""),
                  "model=", ent.get("model", ""))
