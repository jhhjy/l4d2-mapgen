# -*- coding: utf-8 -*-
# P2第2步：离线在出生/安全屋相关区的 spawn_attr 字段置 SPAWN_NO_MOBS(0x2000)。
# 做法：先用 nav_parser 正常解析拿到区 id 清单与 sub_version；再用一个全新的
# BinReader 逐字节复走结构，在读到每区 spawn_attr u32 前记录其绝对文件偏移，
# 对目标区 OR 位后写到测试副本（不覆盖 navgen 成品）。
# 位定义：terrornav.h SpawnAttributeType，SPAWN_NO_MOBS=0x00002000。
import sys, struct, os
sys.path.insert(0, __file__.rsplit("\\", 1)[0])
import nav_parser as P

SRC = r"D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover.nav"
DST_DIR = r"D:\L4D2_Work\_r517\p2_nomobs"
DST = os.path.join(DST_DIR, "r517_rp5_first_takeover.nomobs.nav")
SPAWN_NO_MOBS = 0x00002000

# 与 p2_select_start_areas.py 口径一致：起点区 142 + 同层直连邻居
TARGET_IDS = [142, 1367, 6448, 6449, 6450, 6451, 7020, 7021]

# 第一遍：正常解析，拿 sub_version 与目标区存在性
nav = P.parse_nav(SRC)
sub = nav["header"]["sub_version"]
have = {a["id"]: a for a in nav["areas"]}
missing = [t for t in TARGET_IDS if t not in have]
if missing:
    print("ERROR 目标区不存在:", missing); sys.exit(2)

# 第二遍：复走结构，记录每个目标区 spawn_attr 的绝对偏移与原值
with open(SRC, "rb") as f:
    data = bytearray(f.read())
r = P.BinReader(bytes(data))

# 头部（与 nav_parser.parse_nav 同序）
r.u32()  # magic
r.u32()  # version
r.u32()  # sub_version
r.u32()  # bsp_size
r.u8()   # analyzed
P.read_place_directory(r)
r.u8()   # has_unnamed_places
if sub >= 8:
    if sub >= 12:
        r.cstring()  # zombie_population
    P.read_place_directory(r)  # fog_places
area_count = r.u32()

# 复走单个区，返回 (id, spawn_attr_offset, raw_spawn_attr)
def walk_area():
    aid = r.u32()
    r.i32()               # attr (generic)
    r.vec3(); r.vec3()    # nw, se
    r.f32(); r.f32()      # ne_z, sw_z
    for _d in ("north", "east", "south", "west"):
        n = r.u32()
        for _ in range(n):
            r.u32()
    hc = r.u8()           # hiding count
    for _ in range(hc):
        r.u32(); r.vec3(); r.u8()
    ec = r.u32()          # encounter count
    for _ in range(ec):
        r.u32(); r.u8(); r.u32(); r.u8()
        sc = r.u8()
        for _ in range(sc):
            r.u32(); r.u8()
    r.u16()               # place
    for _ in range(2):    # ladder_conn x2
        n = r.u32()
        for _ in range(n):
            r.u32()
    r.f32(); r.f32()      # earliest[2]
    r.f32(); r.f32(); r.f32(); r.f32()  # light[4]
    sa_off = r.pos        # 这里就是 spawn_attr u32 的起点
    sa = r.u32()
    r.u16()               # fog_place
    vc = r.u32()          # visible count
    for _ in range(vc):
        r.u32(); r.u8()
    r.u32()               # inherit_vis
    return aid, sa_off, sa

patched = []
for _ in range(area_count):
    aid, off, sa = walk_area()
    if aid in TARGET_IDS:
        new_sa = sa | SPAWN_NO_MOBS
        struct.pack_into("<I", data, off, new_sa)
        patched.append((aid, off, sa, new_sa))

os.makedirs(DST_DIR, exist_ok=True)
with open(DST, "wb") as f:
    f.write(data)

print("sub=%d areas=%d patched=%d -> %s" % (sub, area_count, len(patched), DST))
for aid, off, old, new in patched:
    print("  id=%d off=%d spawn_attr 0x%08X -> 0x%08X" % (aid, off, old, new))
if len(patched) != len(TARGET_IDS):
    print("WARN 实际置位数 %d != 目标 %d" % (len(patched), len(TARGET_IDS)))
