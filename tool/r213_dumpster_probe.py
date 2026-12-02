# -*- coding: utf-8 -*-
"""列出 R213 静态大垃圾箱的位置，供正面顶撞测试选点。"""
import re

text = open("maps/maze_alone.vmf", encoding="utf-8", errors="ignore").read()
blocks = re.findall(r"entity\s*\{(.*?)\n\}", text, re.S)
for block in blocks:
    if '"classname" "prop_static"' not in block:
        continue
    match = re.search(r'"model" "([^"]+dumpster_2[^"]*)"', block)
    if not match:
        continue
    origin = re.search(r'"origin" "([^"]+)"', block)
    angles = re.search(r'"angles" "([^"]+)"', block)
    print(origin.group(1) if origin else "-", angles.group(1) if angles else "-")
