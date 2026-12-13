# -*- coding: utf-8 -*-
# 裁定31-2：解官方 23 张战役 BSP 的 ENTITIES lump，定位安全室/checkpoint 房间附近实体。
# 列三样：类名 + 是否带 model *n（brush 实体无 model；prop 有 model）+ 关键键值。
# 目标：把「官方用什么实体、什么形状打 SPAWN_CHECKPOINT」变成可照抄表。
# 官方 23 张 = c1m1..c5m5（stock 战役），排除 chengdu/curling。
import struct, re, os, csv, sys

BSP_DIR = r"D:\L4D2_Work\loose_archive\20261210-2214"
OUT_CSV = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r517_official_checkpoint_entities.csv"

# 官方 23 张 stock 战役图（c5m1 有 waterfront 与 sndscape 两份，取 waterfront）
OFFICIAL = [
    "c1m1_hotel.bsp", "c1m2_streets.bsp", "c1m3_mall.bsp", "c1m4_atrium.bsp",
    "c2m1_highway.bsp", "c2m2_fairgrounds.bsp", "c2m3_coaster.bsp", "c2m4_barns.bsp", "c2m5_concert.bsp",
    "c3m1_plankcountry.bsp", "c3m2_swamp.bsp", "c3m3_shantytown.bsp", "c3m4_plantation.bsp",
    "c4m1_milltown_a.bsp", "c4m2_sugarmill_a.bsp", "c4m3_sugarmill_b.bsp", "c4m4_milltown_b.bsp", "c4m5_milltown_escape.bsp",
    "c5m1_waterfront.bsp", "c5m2_park.bsp", "c5m3_cemetery.bsp", "c5m4_quarter.bsp", "c5m5_bridge.bsp",
]

# 与安全室/checkpoint/属性区/出生相关的关注类名（源码核对）
WATCH = [
    "info_changelevel", "func_nav_attribute_region", "point_nav_attribute_region",
    "func_checkpoint", "info_checkpoint", "prop_door_rotating_checkpoint",
    "info_player_start", "info_survivor_position", "info_survivor_rescue",
    "info_landmark", "game_end", "func_door_rotating", "info_safety_room",
    "func_nav_preferred", "func_nav_avoid",
]


def read_entities_lump(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"VBSP":
        return None
    off, ln = struct.unpack_from("<II", data, 12)
    return data[off:off + ln].decode("latin-1")


def parse_blocks(text):
    blocks = []
    for m in re.finditer(r"\{(.*?)\}", text, re.S):
        d = {}
        for kv in re.finditer(r'"([^"]+)"\s+"([^"]*)"', m.group(1)):
            d[kv.group(1).lower()] = kv.group(2)
        if d:
            blocks.append(d)
    return blocks


rows = []
sweep = {}
for name in OFFICIAL:
    p = os.path.join(BSP_DIR, name)
    if not os.path.exists(p):
        sweep[name] = "MISSING"
        continue
    text = read_entities_lump(p)
    if text is None:
        sweep[name] = "BAD_IDENT"
        continue
    blocks = parse_blocks(text)
    present = {}
    for b in blocks:
        cn = b.get("classname", "?")
        if cn in WATCH:
            present[cn] = present.get(cn, 0) + 1
            model = b.get("model", "")
            has_model = "是(prop)" if model and model.startswith("*") or (model and not model.startswith("*") and model != "") else ("否(brush)" if not model else "是(prop)")
            # 简化：无 model 视为 brush；有 model 字符串视为 prop
            has_model = "brush(无model)" if not model else "prop(model=%s)" % model
            kv = {k: v for k, v in b.items() if k in (
                "targetname", "target", "spawnflags", "parent", "origin",
                "attribute", "nav_attribute", "description", "message", "model")}
            rows.append({
                "map": name.replace(".bsp", ""),
                "classname": cn,
                "origin": b.get("origin", ""),
                "shape": has_model,
                "targetname": b.get("targetname", ""),
                "target": b.get("target", ""),
                "spawnflags": b.get("spawnflags", ""),
                "keyvalues": "; ".join(f"{k}={v}" for k, v in kv.items() if k not in ("targetname", "target", "spawnflags", "parent", "origin", "model")),
            })
    sweep[name] = present

# 写 CSV
with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["map", "classname", "origin", "shape", "targetname", "target", "spawnflags", "keyvalues"])
    w.writeheader()
    w.writerows(rows)

# 终端打印每图命中类名分布（扫描摘要）
for name, pres in sweep.items():
    if pres == "MISSING" or pres == "BAD_IDENT":
        print("%-28s %s" % (name, pres))
    else:
        print("%-28s %s" % (name, ", ".join(f"{k}x{v}" for k, v in sorted(pres.items())) or "(无关注类名)"))
print("\nCSV ->", OUT_CSV, "行数=", len(rows))
