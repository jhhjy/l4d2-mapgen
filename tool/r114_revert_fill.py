# -*- coding: utf-8 -*-
"""R114 收口：把两盏实验补光回退到原冷色，只保留环境光重烘。"""
from __future__ import annotations

import hashlib
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "metro_c3.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / "metro_c3.bsp"
OUT_BSP = ROOT / "maps" / "campaign" / "_r114_ambient_only.bsp"
OLD = b'"228 214 196 255"'
NEW = b'"210 225 245 255"'


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


# VMF：只替换两处 _light 值，保持字节结构与 CRLF。
vmf = VMF.read_bytes()
if vmf.count(OLD) != 2:
    raise RuntimeError(f"VMF 目标暖色数量 {vmf.count(OLD)} != 2")
VMF.write_bytes(vmf.replace(OLD, NEW))

# BSP：只改两个命名实体的 _light，PAKFILE/dct 和各几何 lump 保持。
bsp = BSP(str(BSP_PATH))
patched = 0
for ent in bsp.ents.entities:
    if ent.get("targetname") in ("r89_metro_fill_b", "r89_metro_fill_d"):
        if ent.get("_light") != "228 214 196 255":
            raise RuntimeError(f"{ent.get('targetname')}: _light 不是预期暖色")
        ent["_light"] = "210 225 245 255"
        patched += 1
if patched != 2:
    raise RuntimeError(f"BSP 命中 {patched} 个实体")
bsp.save(str(OUT_BSP))
print({"vmf_bytes": VMF.stat().st_size, "vmf_sha256": sha(VMF.read_bytes()), "bsp_bytes": OUT_BSP.stat().st_size, "bsp_sha256": sha(OUT_BSP.read_bytes()), "patched": patched})
