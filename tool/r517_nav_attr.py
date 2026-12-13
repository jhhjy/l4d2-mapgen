# -*- coding: utf-8 -*-
"""
R517 裁定29：NAV 属性位 + 主连通率统计器（第3步硬验收 / 第2步对照共用）。

用途：
  1. 统计每个区的 spawn_attr（TerrorNavArea 生成属性位，nav_parser.py 的 area["spawn_attr"]），
     重点两条硬验收位：
       SPAWN_CHECKPOINT = 0x00000800 （安全室/检查点区，僵尸在幸存者之前不得进入）
       SPAWN_NO_MOBS    = 0x00002000 （不在此区刷普通尸潮）
     位定义来源：game/server/terror/terrornav.h 的 SpawnAttributeType 枚举。
  2. 统计 header.analyzed（u8，SAVE_NAV_MESH 阶段 GENERATE_FULL 才置 1；
     GENERATE_INCREMENTAL / nav_quicksave=1 保持 0）。
  3. 主连通率：按四方向连接表做并查集/BFS，最大连通分量区数 / 总区数。

用法：
  python r517_nav_attr.py <x.nav> [--json out.json]
输出 JSON 字段：bytes / areas / analyzed / checkpoint_areas / checkpoint_ratio /
  has_no_mobs / no_mobs_areas / main_component / main_ratio / bit_histogram。
本文件所有函数均带中文注释。
"""
import argparse
import json
import sys
from collections import deque

# 位定义（terrornav.h SpawnAttributeType，仅列本轮要用/要观察的）
SPAWN_EMPTY = 0x00000002
SPAWN_STOP_SCAN = 0x00000004
SPAWN_FINALE = 0x00000040
SPAWN_PLAYER_START = 0x00000080
SPAWN_BATTLEFIELD = 0x00000100
SPAWN_NOT_CLEARABLE = 0x00000400
SPAWN_CHECKPOINT = 0x00000800
SPAWN_NO_MOBS = 0x00002000
SPAWN_THREAT = 0x00004000
SPAWN_RESCUE_VEHICLE = 0x00008000
SPAWN_RESCUE_CLOSET = 0x00010000
SPAWN_NOTHREAT = 0x00080000
SPAWN_LYINGDOWN = 0x00100000

# 位号 → 名称，供直方图打印
BIT_NAMES = {
    SPAWN_EMPTY: "EMPTY",
    SPAWN_STOP_SCAN: "STOP_SCAN",
    SPAWN_FINALE: "FINALE",
    SPAWN_PLAYER_START: "PLAYER_START",
    SPAWN_BATTLEFIELD: "BATTLEFIELD",
    SPAWN_NOT_CLEARABLE: "NOT_CLEARABLE",
    SPAWN_CHECKPOINT: "CHECKPOINT",
    SPAWN_NO_MOBS: "NO_MOBS",
    SPAWN_THREAT: "THREAT",
    SPAWN_RESCUE_VEHICLE: "RESCUE_VEHICLE",
    SPAWN_RESCUE_CLOSET: "RESCUE_CLOSET",
    SPAWN_NOTHREAT: "NOTHREAT",
    SPAWN_LYINGDOWN: "LYINGDOWN",
}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("nav")
    ap.add_argument("--json", default="")
    args = ap.parse_args(argv)

    # 复用 nav_parser.py 的解析器，避免重复实现二进制结构
    sys.path.insert(0, __file__.rsplit("\\", 1)[0])
    import nav_parser  # noqa: E402

    nav = nav_parser.parse_nav(args.nav)
    areas = nav["areas"]
    total = len(areas)

    # ---- 统计 spawn_attr 各命中位 ----
    bit_counts = {name: 0 for name in BIT_NAMES.values()}
    checkpoint_ids = []
    nomobs_ids = []
    for a in areas:
        sa = a.get("spawn_attr", 0) & 0xFFFFFFFF
        for bit, name in BIT_NAMES.items():
            if sa & bit:
                bit_counts[name] += 1
        if sa & SPAWN_CHECKPOINT:
            checkpoint_ids.append(a["id"])
        if sa & SPAWN_NO_MOBS:
            nomobs_ids.append(a["id"])

    # ---- 主连通率：按四方向连接表 BFS，取最大分量 ----
    # 注意：连接表存的是目标区 id（parser 按源区方向读出的连接），
    # 主连通判断用「从任一可达的 id」建邻接，做无向并查。
    id_set = {a["id"] for a in areas}
    adj = {a["id"]: set() for a in areas}
    for a in areas:
        for d in ("north", "east", "south", "west"):
            for target in a["connect"].get(d, []):
                if target in adj:
                    adj[a["id"]].add(target)
                    adj[target].add(a["id"])

    seen = set()
    largest = 0
    for start in adj:
        if start in seen:
            continue
        q = deque([start])
        seen.add(start)
        comp = 0
        while q:
            cur = q.popleft()
            comp += 1
            for nb in adj[cur]:
                if nb not in seen:
                    seen.add(nb)
                    q.append(nb)
        if comp > largest:
            largest = comp

    ratio = (largest / total) if total else 0.0
    ck_ratio = (len(checkpoint_ids) / total) if total else 0.0

    result = {
        "file": nav["file"],
        "bytes": nav["bytes"],
        "areas": total,
        "analyzed": nav["header"].get("analyzed"),
        "nav_max_view_distance": nav["header"].get("nav_max_view_distance"),
        "checkpoint_areas": len(checkpoint_ids),
        "checkpoint_ratio": round(ck_ratio, 6),
        "checkpoint_ids": checkpoint_ids,
        "has_no_mobs": len(nomobs_ids) > 0,
        "no_mobs_areas": len(nomobs_ids),
        "no_mobs_ids": nomobs_ids,
        "main_component": largest,
        "main_ratio": round(ratio, 6),
        "bit_histogram": bit_counts,
    }

    line = ("%s bytes=%d areas=%d analyzed=%d checkpoint=%d(%.4f%%) no_mobs=%d "
            "main=%d(%.4f%%) viewdist=%s" % (
                args.nav, result["bytes"], total, result["analyzed"],
                len(checkpoint_ids), ck_ratio * 100.0, len(nomobs_ids),
                largest, ratio * 100.0, result["nav_max_view_distance"]))
    print(line)
    print("bit_histogram:", json.dumps(bit_counts, ensure_ascii=False))

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
        print("已写出：" + args.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
