# -*- coding: utf-8 -*-
"""列出 maze_alone 里街牌/破车的动态位置与朝向。"""
import re

text = open("maps/maze_alone.vmf", encoding="utf-8", errors="ignore").read()
blocks = re.findall(r"entity\s*\{(.*?)\n\}", text, re.S)
for block in blocks:
    match = re.search(r'"model" "(models/props_signs/[^"]+|models/props_vehicles/[^"]+)"', block)
    if not match:
        continue
    origin = re.search(r'"origin" "([^"]+)"', block)
    angles = re.search(r'"angles" "([^"]+)"', block)
    print(match.group(1).split("/")[-1], origin.group(1) if origin else "-", angles.group(1) if angles else "-")
