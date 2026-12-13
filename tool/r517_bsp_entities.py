# -*- coding: utf-8 -*-
"""裁定29 第4步：从 BSP 的 ENTITIES lump（lump 0，ASCII）抽实体，核对 checkpoint 相关类名，
并把实体 origin 投影到 NAV 区内（点在区 XY 多边形内且 Z 落在区高范围）。
用法：python r517_bsp_entities.py <bsp> [nav]
类名清单来自源码：SPAWN_CHECKPOINT 由 PostCustomAnalysis 扫描 info_changelevel 的 AABB 打标
（terrornav.cpp:4857）；安全室/出生相关：info_player_start、info_survivor_rescue、
prop_door_rotating_checkpoint、game_end、info_landmark。本脚本只核对、不改生成器语义。
"""
import struct, sys, re, os

# checkpoint / 安全室相关关注类名（源码核对，非猜测）
WATCH = [
    "info_changelevel", "prop_door_rotating_checkpoint", "func_checkpoint",
    "info_checkpoint", "info_player_start", "info_survivor_rescue",
    "info_landmark", "game_end", "func_door_rotating", "info_survivor_position",
]


def read_entities_lump(bsp_path):
    """读 BSP lump0（ENTITIES）ASCII 文本。BSP v30：lump 目录在偏移 8，每项 16B。"""
    with open(bsp_path, "rb") as f:
        data = f.read()
    assert data[:4] == b"VBSP", "bad BSP ident: %r" % data[:4]
    version = struct.unpack_from("<I", data, 4)[0]
    # 头部：ident(4) version(4) mapRevision(4)，lump 目录从偏移 12 起；每项 offset/len/version/fourCC(16B)
    off, ln = struct.unpack_from("<II", data, 12)  # lump0 = ENTITIES
    return data[off:off + ln].decode("latin-1")


def parse_blocks(text):
    """把 ENTITIES 文本拆成 { key value } 块，返回 dict 列表。"""
    blocks = []
    for m in re.finditer(r"\{(.*?)\}", text, re.S):
        body = m.group(1)
        d = {}
        for kv in re.finditer(r'"([^"]+)"\s+"([^"]*)"', body):
            d[kv.group(1).lower()] = kv.group(2)
        if d:
            blocks.append(d)
    return blocks


def origin_xyz(block):
    o = block.get("origin")
    if not o:
        return None
    try:
        x, y, z = [float(v) for v in o.split()]
        return (x, y, z)
    except ValueError:
        return None


def point_in_area(px, py, z, area, z_tol=24.0, xy_tol=16.0):
    """点是否落在某 nav 区：nav 区为轴对齐矩形（nw/se 两角），XY 落在矩形内且 Z 在面高±tol。"""
    nx, ny, nz = area["nw"]
    ex, ey, ez = area["se"]
    x0, x1 = min(nx, ex), max(nx, ex)
    y0, y1 = min(ny, ey), max(ny, ey)
    zlo = min(nz, ez, area.get("ne_z", nz), area.get("sw_z", nz))
    zhi = max(nz, ez, area.get("ne_z", nz), area.get("sw_z", nz))
    if not (x0 - xy_tol <= px <= x1 + xy_tol):
        return False
    if not (y0 - xy_tol <= py <= y1 + xy_tol):
        return False
    return zlo - z_tol <= z <= zhi + z_tol


def main():
    bsp = sys.argv[1]
    nav = sys.argv[2] if len(sys.argv) > 2 else None
    json_out = None
    if "--json" in sys.argv:
        json_out = sys.argv[sys.argv.index("--json") + 1]
    text = read_entities_lump(bsp)
    blocks = parse_blocks(text)

    nav_areas = None
    if nav:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import nav_parser
        nav_areas = nav_parser.parse_nav(nav)["areas"]

    print("BSP={0} 实体总数={1}".format(os.path.basename(bsp), len(blocks)))
    # 全类名分布
    from collections import Counter
    cnt = Counter(b.get("classname", "?") for b in blocks)
    print("--- 全部类名分布 ---")
    for name, c in cnt.most_common():
        print("  {0:32s} x{1}".format(name, c))

    print("--- checkpoint 相关实体明细 ---")
    watch_rows = []
    has_changelevel = any(b.get("classname") == "info_changelevel" for b in blocks)
    for b in blocks:
        cn = b.get("classname", "")
        if cn in WATCH or "checkpoint" in cn or "changelevel" in cn:
            o = origin_xyz(b)
            hit = []
            if nav_areas and o:
                hit = [a["id"] for a in nav_areas if point_in_area(o[0], o[1], o[2], a)]
            watch_rows.append({
                "classname": cn, "origin": o, "targetname": b.get("targetname", ""),
                "nav_areas": hit, "in_nav": len(hit) > 0,
            })
            inside = " -> nav区命中 {0}".format(hit[:5] if hit else "无（出区）")
            print("  [{0}] origin={1} targetname='{2}'{3}".format(cn, o, b.get("targetname", ""), inside))

    if json_out:
        import json
        audit = {
            "bsp": bsp, "total_entities": len(blocks),
            "classname_histogram": dict(cnt.most_common()),
            "has_info_changelevel": has_changelevel,
            "watch_entities": watch_rows,
            "source": "SPAWN_CHECKPOINT 由 terrornav.cpp:4857 扫描 info_changelevel 的 WorldSpaceAABB 打标；"
                      "SPAWN_NO_MOBS 无自动分析来源，仅编辑器/存档自带（terrorselectiontool.cpp:76）。",
        }
        json.dump(audit, open(json_out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("audit written", json_out)


if __name__ == "__main__":
    main()
