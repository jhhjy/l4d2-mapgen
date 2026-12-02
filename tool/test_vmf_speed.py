# -*- coding: utf-8 -*-
"""验证 srctools VMF 解析速度与实体字段。"""
from __future__ import annotations

import time
from pathlib import Path
from srctools import VMF

p = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\skyscraper_c1.vmf")
t0 = time.time()
vmf = VMF.parse(p)
print("load", time.time() - t0, "entities", len(vmf.entities))
for ent in vmf.entities:
    if ent["classname"] in {"light_environment", "env_sun", "env_fog_controller"}:
        print(ent["classname"], ent.keys())
        break
t0 = time.time()
# 保存到临时文件，验证可写回
out = p.with_suffix(".vmf.srctest")
out.write_text(vmf.export(inc_version=False), encoding="cp1251")
print("save", time.time() - t0, "size", out.stat().st_size)
