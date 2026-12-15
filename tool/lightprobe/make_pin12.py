# -*- coding: utf-8 -*-
"""pin12：修掉"791 盏灯被嵌进最后一个实体"的写入 bug，参数完全照 pin11。

根因：追加用的锚点是 `txt.rstrip().rstrip("}").rstrip()` —— `rstrip("}")` 会把尾部所有 `}` 连续削掉
（末实体闭合 + 文件末闭合），新块就落进了最后一个实体内部；括号总数仍配平，所以查不出来。
pin10 / pin10b / pin10c / pin11 / pin9b 五件同一 bug。

写入纪律（本次落地）：先在内存里拼好全文 → 过 deliver_gate 四条硬断言 → **过了才落盘**。
不过闸门直接抛异常，文件不会生成。

结论：主代理已用 fix_nested_entities.py 直接修好 pin11 交付为 pin11fix（sha 4360b25e…），
本脚本产出的 pin12 与之语义等价（791 个灯 origin 集合完全相同，仅实体 id 编号不同），留作复现件。
"""
import json
import os
import re
import sys

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import vmf_write as W

BASE = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\golden_medium_wall_pin8.vmf"
P11 = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11\golden_medium_wall_pin11.vmf"
OUT_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin12"
OUT = os.path.join(OUT_DIR, "golden_medium_wall_pin12.vmf")

p11 = open(P11, "rb").read().decode("utf-8", "replace")
base_txt = open(BASE, "rb").read().decode("utf-8", "replace")

pat = re.compile(r'"classname"\s+"(light|light_spot)"\s*\n\s*"origin"\s+"([^"]+)"\s*\n'
                 r'(?:[^\n]*\n)*?\s*"_light"\s+"([^"]+)"', re.M)
all11 = [(m.group(1), m.group(2), m.group(3)) for m in pat.finditer(p11)]
base_all = [(m.group(1), m.group(2), m.group(3)) for m in pat.finditer(base_txt)]
print("pin11 文本匹配到 light 块 %d 个；pin8 基座 %d 个" % (len(all11), len(base_all)))

new = [x for x in all11 if x not in base_all]
seen, new_u = set(), []
for t in new:
    if t[1] in seen:
        continue
    seen.add(t[1])
    new_u.append(t)
print("pin11 中不属于 pin8 的灯 = %d 盏" % len(new_u))

targets = [t for t in new_u if t[2].strip() == "255 245 225 70"]
print("其中 255 245 225 70 档 = %d 盏" % len(targets))
pos = [[float(x) for x in o.split()[:3]] for _, o, _l in targets]

ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', base_txt)]
next_id = max(ids) + 10
blocks = []
for v in pos:
    blocks.append(W.light_entity(v[0], v[1], v[2], (255, 245, 225), 70, 350, sid=next_id))
    next_id += 1

out = W.append_top_level(base_txt, blocks)          # 只在最后顶层块之后追加，不削任何 }

# ---- 出口闸门：不过就不落盘 ----
report = W.deliver_gate(out, base_txt, exp_new_lights=len(pos),
                        bright_value=70, bright_count=len(pos), name="pin12")
print(report)

os.makedirs(OUT_DIR, exist_ok=True)
open(OUT, "w", encoding="utf-8", newline="\n").write(out)
print("已写", OUT, os.path.getsize(OUT), "B")

json.dump({"lights_added": len(pos), "entities": 1338 + len(pos),
           "lights_total": 149 + 9 + len(pos), "bright70": len(pos),
           "gate": "PASS(四条)"},
          open(os.path.join(OUT_DIR, "pin12_stats.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)