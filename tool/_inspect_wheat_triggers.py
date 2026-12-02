# 解析 wheat_c1 的终点触发与货车实体，确认走图终点到底踩哪一块。
import re

t = open(r"..\maps\campaign\wheat_c1.vmf", encoding="utf-8", errors="ignore").read()
for m in re.finditer(r"entity\s*\{\s*(.*?)\n\}\n", t, re.S):
    b = m.group(1)
    if not any(k in b for k in ("trigger_multiple", "trigger_once", "airport_fuel_truck")):
        continue
    keys = dict(re.findall(r'"([^"]+)"\s*"([^"]*)"', b))
    print("---", keys.get("classname"), "name=", keys.get("targetname"), "origin=", keys.get("origin"), "model=", keys.get("model"))
    for k in ("OnStartTouch", "OnTrigger", "angles", "spawnflags", "wait", "filenamemodel"):
        if k in keys:
            print("   ", k, "=", keys[k])
