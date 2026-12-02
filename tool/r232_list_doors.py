# -*- coding: utf-8 -*-
"""R232：列出 island_c2 的门/触发/出生相关实体。"""
from __future__ import annotations

import re
import struct
from pathlib import Path

BSP = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c2.bsp")
raw = BSP.read_bytes()
off, ln = struct.unpack_from("<ii", raw, 12)
text = raw[off:off + ln].decode("utf-8", "replace")
for block in re.findall(r"\{[^{}]*\}", text):
    d = {m[0]: m[1] for m in re.findall(r'"([^"]+)"\s+"([^"]*)"', block)}
    cn = d.get("classname", "")
    if cn.startswith("prop_door") or cn.startswith("func_door") or cn in ("trigger_once", "trigger_multiple", "logic_auto"):
        print(f"{cn:22s} | t={d.get('targetname', ''):24s} | {d.get('origin', ''):28s} | ang={d.get('angles', ''):14s} | {d.get('model', '')}")
print("--- spawn ---")
for block in re.findall(r"\{[^{}]*\}", text):
    d = {m[0]: m[1] for m in re.findall(r'"([^"]+)"\s+"([^"]*)"', block)}
    if d.get("classname", "").startswith("info_player"):
        print(d)
