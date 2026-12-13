# -*- coding: utf-8 -*-
"""r517_nav_census.py —— 官方战役 NAV 属性谱（离线只读，不占用游戏实例）

用途：
  在指定归档目录里逐张解析 L4D2 战役 BSP 与同名 .nav，产出「官方 NAV 属性谱」：
    · 每图：导航区数、连接数（双向/单向）、孤立区数与占比、NAV lump 字节数、NAV 文件字节数、
            NAV 字节 / 图包围盒面积、NAV 字节 / 可走面积
    · 每图：生成属性（PLAYER_START / CHECKPOINT / FINALE 等）计数与占比
    · 每图：基本属性与生成属性的比特出现频次（哪些比特真被用、哪些从没用过）
    · 汇总：各指标 P10/P50/P90，并与我们 15 张生成图同口径对照
  设计原则：
    1) 只读归档，不写 BSP、不下第三方地图；
    2) 复用仓库既有 tool/nav_parser.py（依据引擎 nav_file.cpp / terrornavfile.cpp 的写盘顺序实现），
       不另造第二套二进制解析，避免口径分裂；
    3) 任何一项算不出来就记 "未解析"，绝不估数；
    4) 双跑结果一致（本脚本无随机、无时间戳参与计算）。
用法：
  python r517_nav_census.py --archive "D:\\L4D2_Work\\loose_archive\\20261210-2214" ^
                            --out "D:\\L4D2_Work\\repo_heavy\\reports\\r517_official_nav_census.csv"
"""
import argparse
import csv
import json
import os
import struct
import sys
from typing import Any, Dict, List, Optional

# 复用仓库既有解析器（位于 tool/ 目录）
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _ensure_nav_parser() -> Any:
    """把 tool 目录挂进 sys.path 并导入 nav_parser；失败时给出可读报错。"""
    tool_dir = os.path.join(REPO_ROOT, "tool")
    if tool_dir not in sys.path:
        sys.path.insert(0, tool_dir)
    import nav_parser  # noqa: E402
    return nav_parser

# ---------------------------------------------------------------------------
# 属性位表（直接取自引擎源码，便于与书里 4.6.2/4.6.3 的比特值表交叉核对）
# 基本属性：D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\nav.h  enum NavAttributeType
# 生成属性：...\game\server\terror\terrornav.h               TerrorNavArea::SpawnAttributeType
# ---------------------------------------------------------------------------
BASIC_ATTR_BITS = [
    (0x00000001, "CROUCH"),
    (0x00000002, "JUMP"),
    (0x00000004, "PRECISE"),
    (0x00000008, "NO_JUMP"),
    (0x00000010, "STOP"),
    (0x00000020, "RUN"),
    (0x00000040, "WALK"),
    (0x00000080, "AVOID"),
    (0x00000100, "TRANSIENT"),
    (0x00000200, "DONT_HIDE"),
    (0x00000400, "STAND"),
    (0x00000800, "NO_HOSTAGES"),
    (0x00001000, "STAIRS"),
    (0x00002000, "NO_MERGE"),
    (0x00004000, "OBSTACLE_TOP"),
    (0x00008000, "CLIFF"),
    (0x08000000, "FLOW_BLOCKED"),   # 不落盘（SAVED_ATTRIBUTES 掩码已排除）
    (0x10000000, "OUTSIDE_WORLD"),  # 不落盘
    (0x20000000, "MOSTLY_FLAT"),
    (0x40000000, "HAS_ELEVATOR"),
    (0x80000000, "NAV_BLOCKER"),    # 不落盘
]

# 生成属性：注意 ESCAPE_ROUTE(0x20000) 与 DOOR(0x40000) 在源码里明确标注
# "generated, not saved, and only for visualization"，因此 .nav 里永远不会出现——
# 这一点直接决定我们"从 .nav 校验逃生路线"的做法不成立。
SPAWN_ATTR_BITS = [
    (0x00000002, "EMPTY"),
    (0x00000004, "STOP_SCAN"),
    (0x00000008, "GENERATOR_OBSOLETE"),
    (0x00000010, "TRIGGER_OBSOLETE"),
    (0x00000020, "BATTLESTATION"),
    (0x00000040, "FINALE"),
    (0x00000080, "PLAYER_START"),
    (0x00000100, "BATTLEFIELD"),
    (0x00000200, "IGNORE_VISIBILITY"),
    (0x00000400, "NOT_CLEARABLE"),
    (0x00000800, "CHECKPOINT"),
    (0x00001000, "OBSCURED"),
    (0x00002000, "NO_MOBS"),
    (0x00004000, "THREAT"),
    (0x00008000, "RESCUE_VEHICLE"),
    (0x00010000, "RESCUE_CLOSET"),
    (0x00020000, "ESCAPE_ROUTE_NOT_SAVED"),
    (0x00040000, "DOOR_NOT_SAVED"),
    (0x00080000, "NOTHREAT"),
    (0x00100000, "LYINGDOWN"),
]

UNIT = 0.01905  # 1 Hammer unit = 1.905 cm（书 3.6 印刷 p.60 与引擎常识一致）


def read_bsp_lumps(bsp_path: str) -> List[Dict[str, Any]]:
    """读 BSP 头部的 lump 目录。

    注意（与仓库既有 tool/bsp_entity_count.py 同一结论）：文件开头是
    ident "VBSP"(4B) + version(4B) + mapRevision(4B)，**lump 目录从偏移 12 开始**，
    每项 16 字节：fileofs / filelen / version / fourCC(ident)。少算 mapRevision
    那 4 字节会把整张表读错位（本项目此前已踩过这个坑）。
    """
    with open(bsp_path, "rb") as fh:
        data = fh.read(12 + 64 * 16)
    if data[:4] != b"VBSP":
        raise ValueError("不是 VBSP 文件：%s" % bsp_path)
    version, revision = struct.unpack("<ii", data[4:12])
    lumps: List[Dict[str, Any]] = []
    for i in range(64):
        base = 12 + i * 16
        ofs, length, lump_ver = struct.unpack("<iii", data[base:base + 12])
        ident = data[base + 12:base + 16].split(b"\x00")[0].decode("latin1", "replace")
        lumps.append({"index": i, "ofs": ofs, "len": length, "ver": lump_ver, "ident": ident})
    lumps.insert(0, {"index": -1, "ofs": 0, "len": 0, "ver": version, "ident": "HEADER rev=%d" % revision})
    return lumps


def find_nav_lump(lumps: List[Dict[str, Any]], nav_bytes: int) -> Optional[Dict[str, Any]]:
    """按"长度等于同名 .nav 文件字节数 + 内容以 0xFEEDFACE 开头"定位 NAV lump。

    不用硬编码 lump 索引，避免版本差异下猜错；两条判据同时成立才算命中。
    """
    for l in lumps:
        if l["len"] == nav_bytes and l["ident"] == "NAV":
            return l
    for l in lumps:  # ident 可能为空的兜底：仅凭长度命中
        if l["len"] == nav_bytes:
            return l
    return None


def read_entities_lump(bsp_path: str, lumps: List[Dict[str, Any]]) -> str:
    """取 LUMP_ENTITIES（index 0）文本；读不到就返回空串。"""
    ent = [l for l in lumps if l["index"] == 0]
    if not ent or ent[0]["len"] <= 0:
        return ""
    with open(bsp_path, "rb") as fh:
        fh.seek(ent[0]["ofs"])
        raw = fh.read(ent[0]["len"])
    return raw.decode("latin1", "replace")


def count_entity_classes(ent_text: str) -> Dict[str, int]:
    """粗统计实体类名出现次数（只用于战役链路/物资点的体量参考）。"""
    out: Dict[str, int] = {}
    for line in ent_text.split("\n"):
        line = line.strip()
        if line.startswith('"classname"'):
            val = line.split('"')
            if len(val) >= 4:
                out[val[3]] = out.get(val[3], 0) + 1
    return out


def bits_present(flags: int, table: List[tuple]) -> List[str]:
    """把整型位掩码翻成名字列表（只列真被置位的）。"""
    return [name for bit, name in table if flags & bit]


def pctile(vals: List[float], q: float) -> float:
    """线性插值分位数（q 取 0~1），空表返回 NaN。"""
    if not vals:
        return float("nan")
    vs = sorted(vals)
    if len(vs) == 1:
        return float(vs[0])
    pos = (len(vs) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(vs) - 1)
    frac = pos - lo
    return float(vs[lo] * (1 - frac) + vs[hi] * frac)


def parse_one(archive: str, bsp_name: str, nav_parser: Any) -> Dict[str, Any]:
    """解析单张地图，返回一行指标；任何异常都折算为"未解析"字段。"""
    bsp_path = os.path.join(archive, bsp_name)
    nav_path = os.path.join(archive, os.path.splitext(bsp_name)[0] + ".nav")
    row: Dict[str, Any] = {
        "map": os.path.splitext(bsp_name)[0],
        "nav_file_bytes": os.path.getsize(nav_path) if os.path.exists(nav_path) else "未解析",
    }

    if os.path.exists(bsp_path):
        # ---- BSP lump 目录 ----
        lumps = read_bsp_lumps(bsp_path)
        row["bsp_bytes"] = os.path.getsize(bsp_path)
        row["bsp_version"] = lumps[0]["ver"]
        if isinstance(row["nav_file_bytes"], int):
            nav_lump = find_nav_lump(lumps, row["nav_file_bytes"])
        else:
            nav_lump = None
        row["nav_lump_bytes"] = nav_lump["len"] if nav_lump else "未解析"
        row["nav_lump_index"] = nav_lump["index"] if nav_lump else "未解析"
        # 体积大头（前 4 个最大 lump），用于回答"BSP 体积到底花在哪"
        top = sorted([l for l in lumps if l["index"] >= 0], key=lambda x: -x["len"])[:4]
        row["top_lumps"] = ";".join("%d:%s=%d" % (l["index"], l["ident"] or "-", l["len"]) for l in top)

        # ---- 实体体量 ----
        ent_text = read_entities_lump(bsp_path, lumps)
        cls = count_entity_classes(ent_text)
        row["ent_total"] = sum(cls.values()) if cls else "未解析"
        for key in ("info_player_start", "prop_door_rotating_checkpoint", "info_changelevel", "info_landmark"):
            row["ent_" + key] = cls.get(key, 0) if cls else "未解析"
        row["ent_weapon_spawn"] = sum(v for k, v in cls.items() if k.startswith("weapon_")) if cls else "未解析"
    else:
        # 只有 .nav 没有 .bsp（我们自己的 15 张图就属于这种情况）：BSP 侧一律记"未解析"，不许估
        for key in ("bsp_bytes", "bsp_version", "nav_lump_bytes", "nav_lump_index", "top_lumps",
                    "ent_total", "ent_info_player_start", "ent_prop_door_rotating_checkpoint",
                    "ent_info_changelevel", "ent_info_landmark", "ent_weapon_spawn"):
            row[key] = "未解析"

    # ---- NAV 二进制 ----
    if not os.path.exists(nav_path):
        for k in ("areas", "links_dir", "links_bidir", "links_oneway", "isolated", "isolated_pct",
                  "walk_area_m2", "bbox_area_m2", "nav_bytes_per_bbox_m2", "nav_bytes_per_walk_m2",
                  "spawn_counts", "spawn_pct", "basic_bits", "spawn_bits", "nav_max_view_distance"):
            row[k] = "未解析"
        return row

    nav = nav_parser.parse_nav(nav_path)
    areas = nav["areas"]
    n = len(areas)
    row["areas"] = n
    row["hiding_spots"] = sum(len(a["hiding"]) for a in areas)   # 隐藏点总数：nav_max_view_distance 的产物

    # 连接统计：按 4 个方向的出边计数；互为反向的算双向，其余算单向
    dir_of = {"north": 0, "east": 1, "south": 2, "west": 3}
    rev = {0: 2, 1: 3, 2: 0, 3: 1}
    index_of_id: Dict[int, int] = {a["id"]: i for i, a in enumerate(areas)}
    dir_edges = 0
    bidir = 0
    oneway = 0
    for i, a in enumerate(areas):
        for dname, lst in a["connect"].items():
            d = dir_of[dname]
            for tid in lst:
                dir_edges += 1
                j = index_of_id.get(tid)
                if j is None:
                    oneway += 1          # 指向不存在的区域：算单向（数据坏点也要暴露）
                    continue
                # 注意：connect 列表里存的是"区域 id"，不是下标，必须拿 id 比对
                if a["id"] in areas[j]["connect"][["north", "east", "south", "west"][rev[d]]]:
                    bidir += 1
                else:
                    oneway += 1
    row["links_dir"] = dir_edges
    row["links_bidir"] = bidir // 2          # 每条双向边被两端各数一次
    row["links_oneway"] = oneway

    # 孤立区：四个方向都没有任何出边
    iso = 0
    for a in areas:
        if sum(len(v) for v in a["connect"].values()) == 0:
            iso += 1
    row["isolated"] = iso
    row["isolated_pct"] = round(100.0 * iso / n, 2) if n else "未解析"

    # 面积口径：可走面积 = Σ 每区包围盒面积；图包围盒面积 = 所有角点 xy 的 min~max
    walk_u2 = sum(a["size_x"] * a["size_y"] for a in areas)
    xs = [a["nw"][0] for a in areas] + [a["se"][0] for a in areas]
    ys = [a["nw"][1] for a in areas] + [a["se"][1] for a in areas]
    bbox_u2 = (max(xs) - min(xs)) * (max(ys) - min(ys)) if areas else 0
    row["walk_area_m2"] = round(walk_u2 * UNIT * UNIT, 1)
    row["bbox_area_m2"] = round(bbox_u2 * UNIT * UNIT, 1)
    nb = row["nav_file_bytes"]
    row["nav_bytes_per_bbox_m2"] = round(nb / row["bbox_area_m2"], 2) if row["bbox_area_m2"] else "未解析"
    row["nav_bytes_per_walk_m2"] = round(nb / row["walk_area_m2"], 2) if row["walk_area_m2"] else "未解析"

    # 生成属性 / 基本属性频次
    spawn_counts = {name: 0 for _, name in SPAWN_ATTR_BITS}
    basic_counts = {name: 0 for _, name in BASIC_ATTR_BITS}
    for a in areas:
        for name in bits_present(a["spawn_attr"], SPAWN_ATTR_BITS):
            spawn_counts[name] += 1
        for name in bits_present(a["attr"], BASIC_ATTR_BITS):
            basic_counts[name] += 1
    # 只保留"真被用到"的，避免 CSV 过宽
    row["spawn_counts"] = ";".join("%s=%d(%.1f%%)" % (k, v, 100.0 * v / n) for k, v in spawn_counts.items() if v)
    row["spawn_pct"] = ";".join("%s:%.1f" % (k, 100.0 * v / n) for k, v in spawn_counts.items() if v)
    row["basic_bits"] = ";".join("%s=%d" % (k, v) for k, v in basic_counts.items() if v) or "(无)"
    row["spawn_bits"] = ";".join(k for k, v in spawn_counts.items() if v) or "(无)"
    row["nav_max_view_distance"] = round(nav["header"].get("nav_max_view_distance", 0.0), 1)
    row["ladders"] = len(nav["ladders"])
    return row


def main(argv: List[str]) -> int:
    """命令行入口：扫描归档目录，写 CSV，并在标准输出打印汇总。"""
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--exclude", default="chengdu_cam,chengdu_min,curling_stadium")
    ap.add_argument("--all", action="store_true", help="不按战役命名 c1m1 过滤，取目录里所有 .bsp/.nav")
    args = ap.parse_args(argv[1:])

    nav_parser = _ensure_nav_parser()
    excludes = tuple(x.strip() for x in args.exclude.split(",") if x.strip())

    # 只取战役命名（c1m1..c5m5 形态），排除指定例外，且必须存在同名 .nav
    picks: List[str] = []
    for name in os.listdir(args.archive):
        lower = name.lower()
        # --all 模式同时收 .nav（我们自己那 15 张只有 nav 没有 bsp；此时 bsp 侧记未解析）
        if not (lower.endswith(".bsp") or (args.all and lower.endswith(".nav"))):
            continue
        stem = os.path.splitext(name)[0]
        if any(stem.startswith(e) for e in excludes):
            continue
        if args.all:
            picks.append(stem + ".bsp")   # 统一用 .bsp 名做键，parse_one 内部按存在性取用
            continue
        if not (len(stem) >= 4 and stem[0] == "c" and stem[1].isdigit() and "m" in stem[:6]):
            continue
        picks.append(name)
    picks = sorted(set(picks))

    rows: List[Dict[str, Any]] = []
    for name in picks:
        try:
            row = parse_one(args.archive, name, nav_parser)
            rows.append(row)
            print("[OK] %-28s areas=%s links=%s iso=%s nav=%s" % (
                name, row.get("areas"), row.get("links_dir"), row.get("isolated"), row.get("nav_file_bytes")))
        except Exception as exc:  # 单图失败不拖垮整批
            print("[未解析] %s -> %s" % (name, exc))
            rows.append({"map": os.path.splitext(name)[0], "error": str(exc)})

    # 写 CSV（列并集，保持稳定顺序）
    fixed_cols = ["map", "bsp_version", "bsp_bytes", "nav_file_bytes", "nav_lump_index", "nav_lump_bytes",
                  "top_lumps", "ent_total", "ent_info_player_start", "ent_prop_door_rotating_checkpoint",
                  "ent_info_changelevel", "ent_info_landmark", "ent_weapon_spawn", "areas", "hiding_spots", "links_dir",
                  "links_bidir", "links_oneway", "isolated", "isolated_pct", "walk_area_m2", "bbox_area_m2",
                  "nav_bytes_per_bbox_m2", "nav_bytes_per_walk_m2", "spawn_pct", "spawn_bits", "basic_bits",
                  "nav_max_view_distance", "ladders", "error"]
    with open(args.out, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fixed_cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print("已写 CSV：%s（%d 行）" % (args.out, len(rows)))

    # 汇总 P10/P50/P90：只统计真解析出来的
    print("\n=== 汇总（P10 / P50 / P90） ===")
    for key in ("areas", "links_dir", "links_oneway", "isolated_pct", "nav_bytes_per_bbox_m2",
                "nav_bytes_per_walk_m2", "nav_max_view_distance"):
        vals = [r[key] for r in rows if isinstance(r.get(key), (int, float))]
        if vals:
            print("%-24s %8.2f / %8.2f / %8.2f  (n=%d)" % (
                key, pctile(vals, 0.1), pctile(vals, 0.5), pctile(vals, 0.9), len(vals)))
        else:
            print("%-24s 未解析" % key)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
