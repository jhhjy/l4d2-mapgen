# -*- coding: utf-8 -*-
# 校验：整份 NAV 里是否存在任何非零 spawn_attr（确认字段可读、不是全零坏读），
# 并打印起点/救援命中区的原始 spawn_attr。
import sys
sys.path.insert(0, __file__.rsplit("\\", 1)[0])
import nav_parser

NAV = r"D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover.nav"
nav = nav_parser.parse_nav(NAV)
nz = []
for a in nav["areas"]:
    if a.get("spawn_attr", 0) & 0xFFFFFFFF:
        nz.append((a["id"], a["spawn_attr"] & 0xFFFFFFFF))
print("非零 spawn_attr 区数=%d / %d" % (len(nz), len(nav["areas"])))
for i, v in nz[:20]:
    print("  id=%d spawn_attr=0x%08X" % (i, v))
for tid in (142, 143, 108):
    a = next((x for x in nav["areas"] if x["id"] == tid), None)
    if a:
        print("id=%d spawn_attr=0x%08X nw=%s se=%s" % (
            tid, a["spawn_attr"] & 0xFFFFFFFF,
            [round(v, 1) for v in a["nw"]], [round(v, 1) for v in a["se"]]))
