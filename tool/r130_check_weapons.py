# -*- coding: utf-8 -*-
"""列出 metro_c3 出生点、武器刷新点、checkpoint 与长椅包围盒，检查是否重叠。"""
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OLD = ROOT / "maps" / "r130_metro_c3_locker_backup_20261128-2130" / "metro_c3.bsp"
raw = OLD.read_bytes()
off, length = struct.unpack_from("<ii", raw, 12)
ent = raw[off:off + length].decode("utf-8", "replace")
blocks = re.findall(r"\{[^{}]*\}", ent)
rows = []
for b in blocks:
    rows.append({m[0]: m[1] for m in re.findall(r'"([^"]+)"\s+"([^"]*)"', b)})

for r in rows:
    cn = r.get("classname", "")
    if cn.startswith("weapon") or cn in ("info_player_start", "checkpoint", "prop_dynamic"):
        print(cn, "|", r.get("targetname", ""), "|", r.get("origin", ""), "|", r.get("angles", ""), "|", r.get("model", ""))

# 长椅轴对齐包围盒：origin(-858,-2019,-767)，长 78 沿 Y，深 33.67 沿 X，高 48.43
bx = (-858 - 33.67 / 2, -858 + 33.67 / 2)
by = (-2019 - 78 / 2, -2019 + 78 / 2)
print("bench_x", bx, "bench_y", by)
for r in rows:
    if r.get("classname", "").startswith("weapon"):
        try:
            x, y, z = [float(v) for v in r.get("origin", "").split()]
        except ValueError:
            continue
        inside = bx[0] <= x <= bx[1] and by[0] <= y <= by[1]
        print("WEAPON", r.get("classname"), x, y, z, "INSIDE_BENCH" if inside else "clear")
