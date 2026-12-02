# -*- coding: utf-8 -*-
"""统计 maze_alone VMF 里剩余的 prop_dynamic 模型。"""
import re
import collections

path = "maps/maze_alone.vmf"
text = open(path, encoding="utf-8", errors="ignore").read()
blocks = re.findall(r"entity\s*\{(.*?)\n\}", text, re.S)
models = collections.Counter()
parents = collections.Counter()
for block in blocks:
    if '"classname" "prop_dynamic"' not in block:
        continue
    match = re.search(r'"model" "([^"]+)"', block)
    if match:
        models[match.group(1).split("/")[-1]] += 1
    parent = re.search(r'"parentname" "([^"]+)"', block)
    if parent:
        parents[parent.group(1)] += 1
print("TOTAL", sum(models.values()))
for name, count in models.most_common():
    print(count, name)
print("PARENTS", parents.most_common(10))
