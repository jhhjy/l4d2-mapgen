# -*- coding: utf-8 -*-
"""统计 VMF 中 prop_static 的模型名。"""
import re
import collections

text = open("maps/maze_alone.vmf", encoding="utf-8", errors="ignore").read()
blocks = re.findall(r"entity\s*\{(.*?)\n\}", text, re.S)
models = collections.Counter()
for block in blocks:
    if '"classname" "prop_static"' not in block:
        continue
    match = re.search(r'"model" "([^"]+)"', block)
    if match:
        models[match.group(1).split("/")[-1]] += 1
print("TOTAL", sum(models.values()))
for name, count in models.most_common():
    print(count, name)
