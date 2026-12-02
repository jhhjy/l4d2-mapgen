# -*- coding: utf-8 -*-
"""快速对比旧/新样张的实体与 prop 数。"""
import re
from pathlib import Path

for p in [
    Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_demo_wheat\_smoke2\wheat_demo.vmf"),
    Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_aesthetic_probe200c_novs_20261124\wheat_clean200c_novs_20261124.vmf"),
]:
    text = p.read_text(encoding="utf-8", errors="replace")
    print(p.name, "props", len(re.findall(r'"classname"\s+"prop_', text)), "entities", len(re.findall(r'"classname"', text)))
