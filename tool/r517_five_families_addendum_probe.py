# -*- coding: utf-8 -*-
"""
r517_five_families_addendum_probe.py —— 补查第二轮：宽泛线索扫描（只读）

在补查一的关键词之外，放宽口径确认两件事：
  1) 全量材质名里是否存在 sand/sack/dirt/earth/pole/street/metal/fort 相关面；
  2) 任意实体（不限 classname）的 model/targetname/任何键里是否含
     sandbag/sack/lamp/streetlight/pole 线索，避免漏看非 prop 实现。
结果只打印，不落正式产物。
"""
import collections
import os
import re
import sys

TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOL_DIR)
from r517_five_families_scan import LEVELS, BSP_DIR
from srctools.bsp import BSP

# 宽泛材质线索
MAT_BROAD = re.compile(r"sand|sack|dirt|earth|pole|street|fort|barricade|lamp",
                       re.IGNORECASE)
# 实体键线索
ENT_BROAD = re.compile(r"sandbag|sack|lamp|streetlight|pole|barricade",
                       re.IGNORECASE)

for name in LEVELS:
    path = os.path.join(BSP_DIR, name + ".bsp")
    bsp = BSP(path)

    # 1) 全量材质名宽泛匹配
    mat_cnt = collections.Counter()
    for fc in bsp.faces:
        ti = getattr(fc, "texinfo", None)
        td = getattr(ti, "_info", None) if ti else None
        mat = getattr(td, "mat", None) if td else None
        if mat:
            mat_cnt[mat] += 1
    mat_hits = {m: n for m, n in mat_cnt.items() if MAT_BROAD.search(m)}
    if mat_hits:
        print("[材质] %s" % name)
        for m, n in sorted(mat_hits.items(), key=lambda kv: -kv[1]):
            print("   %5d  %s" % (n, m))

    # 2) 任意实体键宽泛匹配（classname/model/targetname 等全键拼接）
    for e in bsp.ents.entities:
        blob = " ".join(str(v) for v in e.keys()) + " " + \
               " ".join(str(e.get(k, "")) for k in
                        ("classname", "model", "targetname", "origin", "message"))
        if ENT_BROAD.search(blob):
            print("[实体] %s  %s  model=%s  target=%s" %
                  (name, e.get("classname", ""),
                   e.get("model", ""), e.get("targetname", "")))
