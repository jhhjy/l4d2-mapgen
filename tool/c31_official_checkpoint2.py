# -*- coding: utf-8 -*-
# 裁定31-2(定稿)：23 张官方战役 BSP，只保留安全室/checkpoint/属性区相关实体，
# 纠正形状口径：model=*N 是「绑定brush模型」(brush实体)，非 prop；prop 是 models/*.mdl。
# 输出精简 CSV + 每图存在性统计（brush 实体计数）。
import struct, re, os, csv

BSP_DIR = r"D:\L4D2_Work\loose_archive\20261210-2214"
OUT_CSV = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r517_official_checkpoint_entities.csv"
OFFICIAL = [
    "c1m1_hotel.bsp", "c1m2_streets.bsp", "c1m3_mall.bsp", "c1m4_atrium.bsp",
    "c2m1_highway.bsp", "c2m2_fairgrounds.bsp", "c2m3_coaster.bsp", "c2m4_barns.bsp", "c2m5_concert.bsp",
    "c3m1_plankcountry.bsp", "c3m2_swamp.bsp", "c3m3_shantytown.bsp", "c3m4_plantation.bsp",
    "c4m1_milltown_a.bsp", "c4m2_sugarmill_a.bsp", "c4m3_sugarmill_b.bsp", "c4m4_milltown_b.bsp", "c4m5_milltown_escape.bsp",
    "c5m1_waterfront.bsp", "c5m2_park.bsp", "c5m3_cemetery.bsp", "c5m4_quarter.bsp", "c5m5_bridge.bsp",
]
# 只留与 checkpoint 打位/安全室/属性区直接相关的类
WATCH = {
    "func_nav_attribute_region", "point_nav_attribute_region", "info_changelevel",
    "prop_door_rotating_checkpoint", "func_checkpoint", "info_checkpoint",
    "info_landmark", "game_end", "info_player_start",
}

def read_lump(path):
    with open(path, "rb") as f:
        d = f.read()
    if d[:4] != b"VBSP":
        return None
    off, ln = struct.unpack_from("<II", d, 12)
    return d[off:off + ln].decode("latin-1")

def parse_blocks(text):
    out = []
    for m in re.finditer(r"\{(.*?)\}", text, re.S):
        bd = {}
        for kv in re.finditer(r'"([^"]+)"\s+"([^"]*)"', m.group(1)):
            bd[kv.group(1).lower()] = kv.group(2)
        if bd:
            out.append(bd)
    return out

rows = []
presence = {}
for name in OFFICIAL:
    p = os.path.join(BSP_DIR, name)
    if not os.path.exists(p):
        presence[name] = "MISSING"; continue
    text = read_lump(p)
    if text is None:
        presence[name] = "BAD_IDENT"; continue
    blocks = parse_blocks(text)
    cnt = {}
    for b in blocks:
        cn = b.get("classname", "?")
        if cn not in WATCH:
            continue
        model = b.get("model", "")
        if not model:
            shape = "point(无模型)"
        elif model.startswith("*"):
            shape = "brush(绑定模型%s)" % model
        else:
            shape = "prop(model=%s)" % model
        # 关键键值（属性区/changelevel 的 map/landmark/spawnflags/precise/crouch/stairs）
        keep = {k: b.get(k, "") for k in
                ("targetname", "spawnflags", "map", "landmark", "precise", "crouch", "stairs", "speed")}
        kv = "; ".join(f"{k}={v}" for k, v in keep.items() if v != "")
        rows.append({"map": name[:-4], "classname": cn, "origin": b.get("origin", ""),
                     "shape": shape, "keyvalues": kv})
        cnt[cn] = cnt.get(cn, 0) + 1
    presence[name] = cnt

with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["map", "classname", "origin", "shape", "keyvalues"])
    w.writeheader(); w.writerows(rows)

# 统计：23 张里含 brush 属性区(func/point_nav_attribute_region)、含 info_changelevel、含 checkpoint 门 prop 的张数
n_attr = n_change = n_door = n_anybrush = 0
for name in OFFICIAL:
    c = presence.get(name, {})
    if isinstance(c, dict):
        if c.get("func_nav_attribute_region") or c.get("point_nav_attribute_region"):
            n_attr += 1; n_anybrush += 1
        if c.get("info_changelevel"):
            n_change += 1
        if c.get("prop_door_rotating_checkpoint"):
            n_door += 1
print("含 func/point_nav_attribute_region(brush属性区) 的图数 =", n_attr, "/23")
print("含 info_changelevel 的图数 =", n_change, "/23")
print("含 prop_door_rotating_checkpoint(可见checkpoint门prop) 的图数 =", n_door, "/23")
print("CSV rows =", len(rows), "->", OUT_CSV)
print("\n--- 每图存在性 ---")
for name in OFFICIAL:
    c = presence.get(name)
    if isinstance(c, dict):
        print("%-26s %s" % (name[:-4], ", ".join(f"{k}x{v}" for k, v in sorted(c.items()))))
    else:
        print("%-26s %s" % (name[:-4], c))
