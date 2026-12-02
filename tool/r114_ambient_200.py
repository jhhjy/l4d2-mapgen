# -*- coding: utf-8 -*-
"""R114 环境光第二次调参：暖色不变，亮度 220 -> 200。"""
from __future__ import annotations

import hashlib
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "metro_c3.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / "metro_c3.bsp"
OUT_BSP = ROOT / "maps" / "campaign" / "_r114_ambient200.bsp"
OLD = b'"112 108 100 220"'
NEW = b'"112 108 100 200"'


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


vmf = VMF.read_bytes()
if vmf.count(OLD) != 2:
    raise RuntimeError(f"VMF 旧 ambient 数量 {vmf.count(OLD)} != 2")
VMF.write_bytes(vmf.replace(OLD, NEW))

bsp = BSP(str(BSP_PATH))
patched = 0
for ent in bsp.ents.entities:
    if ent.get("classname") == "light_environment":
        for key in ("_ambient", "_ambientHDR"):
            if ent.get(key) == "112 108 100 220":
                ent[key] = "112 108 100 200"
                patched += 1
if patched != 2:
    raise RuntimeError(f"BSP 命中 ambient 字段 {patched} != 2")
bsp.save(str(OUT_BSP))
print({"vmf_bytes": VMF.stat().st_size, "vmf_sha256": sha(VMF.read_bytes()), "bsp_bytes": OUT_BSP.stat().st_size, "bsp_sha256": sha(OUT_BSP.read_bytes()), "patched": patched})
