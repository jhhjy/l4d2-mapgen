# -*- coding: utf-8 -*-
# =============================================================================
# r517_area_metrics.py —— P4 前置：NAV 区面积基线测量（纯离线，吃现成 .nav，不开游戏）
#
# 口径声明（裁定 34，避免与历史数字对不上时乱改算法）：
#   · 本脚本唯一口径 = 矩形口径：nav_parser 只提供 nw/se 轴对齐包围矩形，无多边形角点；
#     单区面积 = |se.x-nw.x| × |se.y-nw.y|（u²，矩形投影，非鞋钉多边形）。
#   · 单位：1 u = 0.0254 m，1 u² = 0.00064516 m²。
#   · 总可走面积 m² = 各区 m² 直接求和（相邻区可能重叠，为上界，不做去重）。
#   · 每 m² 信息量 B/m² = NAV 文件字节数 ÷ 总可走面积 m²。
#   · 百分位用线性插值（P25/P50/P75）。
#   · 历史给定四套数已作废，禁止复述/对照；P50≤3m² 目标挂起·不作判据；阈值以
#     reports\r517_criteria.json 为唯一判据源，脚本不写死。
#
# 语料：
#   我们：D:\L4D2_Work\_r517\ 下非空 .nav（control 探针/42B 空文件排除，清单写入 summary）
#   官方：D:\L4D2_Work\loose_archive\20261210-2214\ 下 c<章>m<关> 战役图，
#         排除 chengdu_cam / chengdu_min / curling_stadium。
#
# 产物：
#   reports\r517_area_metrics_ours.csv
#   reports\r517_area_metrics_official.csv
#   reports\r517_area_metrics_summary.md
# 只读 tool\ 与给定语料；不联网、不装软件、不调游戏。
# =============================================================================

from __future__ import annotations

import csv
import math
import statistics as st
import sys
from pathlib import Path

TOOL_DIR = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
sys.path.insert(0, str(TOOL_DIR))
import nav_parser  # 现成 NAV 解析器（只读复用，不修改）

REPORTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
OURS_ROOT = Path(r"D:\L4D2_Work\_r517")
OFFICIAL_ROOT = Path(r"D:\L4D2_Work\loose_archive\20261210-2214")

M_PER_U = 0.0254                 # 1 u = 0.0254 m
M2_PER_U2 = M_PER_U * M_PER_U    # 1 u² = 0.00064516 m²
MIN_BYTES = 1024                 # 小于此字节视为空/探针，排除

# 官方排除名单（按要求）
OFFICIAL_EXCLUDE = {"chengdu_cam.nav", "chengdu_min.nav", "curling_stadium.nav"}


def percentile(sorted_vals, q):
    """线性插值百分位（q∈0..1）；空列表返回 None。"""
    if not sorted_vals:
        return None
    n = len(sorted_vals)
    if n == 1:
        return sorted_vals[0]
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    frac = pos - lo
    return sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac


def _rect_m2(a):
    """单区矩形投影面积 m²：|dx|·|dy|（nw/se 包围盒，无多边形角点）。"""
    dx = abs(a["se"][0] - a["nw"][0])
    dy = abs(a["se"][1] - a["nw"][1])
    return dx * dy * M2_PER_U2, dx * dy


def _main_component(areas):
    """按 connect 四向邻接做 BFS，返回最大连通块的区下标集合。"""
    idx = {a["id"]: i for i, a in enumerate(areas)}
    adj = {i: set() for i in range(len(areas))}
    for i, a in enumerate(areas):
        for dr in ("north", "east", "south", "west"):
            for t in a["connect"].get(dr, []):
                if t in idx:
                    adj[i].add(idx[t])
                    adj[idx[t]].add(i)
    seen, best = set(), set()
    for s in range(len(areas)):
        if s in seen:
            continue
        stack, cur = [s], set()
        while stack:
            c = stack.pop()
            if c in seen:
                continue
            seen.add(c)
            cur.add(c)
            for n in adj[c]:
                if n not in seen:
                    stack.append(n)
        if len(cur) > len(best):
            best = cur
    return best


def measure_nav(path: Path):
    """解析单个 .nav，返回该区面积指标字典；解析失败返回 None。
    同时给「全部区」与「主连通块」两套，便于和历史给定数字对口径。"""
    try:
        nav = nav_parser.parse_nav(str(path))
    except Exception as e:  # 空文件/结构错位不致命，跳过并记录
        return {"error": str(e)}
    areas = nav["areas"]
    # 每区矩形投影面积（m²）与 u²
    areas_m2, total_u2 = [], 0.0
    for a in areas:
        m2, u2 = _rect_m2(a)
        total_u2 += u2
        areas_m2.append(m2)
    s = sorted(areas_m2)
    total_m2 = sum(areas_m2)
    bytes_n = nav["bytes"]

    # 主连通块口径（剔除孤岛/附属小块）
    main_idx = _main_component(areas)
    main_m2 = [areas_m2[i] for i in main_idx]
    main_s = sorted(main_m2)
    main_total = sum(main_m2)

    return {
        "file": str(path),
        "name": path.name,
        "areas_n": len(areas),
        "main_n": len(main_idx),
        "total_u2": round(total_u2, 1),
        "total_m2": round(total_m2, 2),
        "p25_m2": round(percentile(s, 0.25), 3),
        "p50_m2": round(percentile(s, 0.50), 3),
        "p75_m2": round(percentile(s, 0.75), 3),
        "mean_m2": round(sum(areas_m2) / len(areas_m2), 3) if areas_m2 else None,
        "max_m2": round(max(areas_m2), 3) if areas_m2 else None,
        "main_p50_m2": round(percentile(main_s, 0.50), 3),
        "main_mean_m2": round(sum(main_m2) / len(main_m2), 3) if main_m2 else None,
        "main_total_m2": round(main_total, 2),
        "bytes": bytes_n,
        "b_per_m2": round(bytes_n / total_m2, 2) if total_m2 > 0 else None,
        "main_b_per_m2": round(bytes_n / main_total, 2) if main_total > 0 else None,
    }


def collect_ours():
    """枚举 _r517 下 .nav；排除 control 探针目录与空文件，返回(行, 排除清单)。"""
    rows, skipped = [], []
    for p in OURS_ROOT.rglob("*.nav"):
        # control 目录为探针/试跑，不计入正式语料
        if "control" in p.parts:
            skipped.append((str(p), "control 探针目录"))
            continue
        if p.stat().st_size < MIN_BYTES:
            skipped.append((str(p), f"仅 {p.stat().st_size}B，空/探针"))
            continue
        r = measure_nav(p)
        if r is None or "error" in r:
            skipped.append((str(p), "解析失败: " + str(r.get("error", ""))))
            continue
        rows.append(r)
    return rows, skipped


def collect_official():
    """枚举官方目录，只收 c<章>m<关> 战役图，排除指定三张。"""
    rows, skipped = [], []
    import re
    pat = re.compile(r"^c\d+m\d", re.IGNORECASE)
    for p in OFFICIAL_ROOT.glob("*.nav"):
        if p.name in OFFICIAL_EXCLUDE:
            skipped.append((str(p), "按要求排除"))
            continue
        if not pat.match(p.name):
            skipped.append((str(p), "非战役图命名（探针/测试/自制）"))
            continue
        if p.stat().st_size < MIN_BYTES:
            skipped.append((str(p), f"仅 {p.stat().st_size}B，空/探针"))
            continue
        r = measure_nav(p)
        if r is None or "error" in r:
            skipped.append((str(p), "解析失败: " + str(r.get("error", ""))))
            continue
        rows.append(r)
    return rows, skipped


def group_stats(rows):
    """聚合各图派生量：各图 P50 中位、各图均值的中位、分组 B/m²。"""
    map_p50, map_mean = [], []
    total_m2, total_bytes = 0.0, 0
    main_m2, main_bytes = 0.0, 0
    for r in rows:
        map_p50.append(r["p50_m2"])
        map_mean.append(r["mean_m2"])
        total_m2 += r["total_m2"]
        total_bytes += r["bytes"]
        main_m2 += r["main_total_m2"]
        main_bytes += r["bytes"]
    return {
        "median_of_map_p50": round(st.median(map_p50), 3) if map_p50 else None,
        "median_of_map_mean": round(st.median(map_mean), 3) if map_mean else None,
        "group_b_per_m2": round(total_bytes / total_m2, 2) if total_m2 > 0 else None,
        "group_main_b_per_m2": round(main_bytes / main_m2, 2) if main_m2 > 0 else None,
        "total_m2": round(total_m2, 2),
        "total_bytes": total_bytes,
    }


def write_csv(path: Path, rows):
    """写出单图明细表（含全部区与主连通块两套口径）。"""
    cols = ["name", "areas_n", "main_n", "total_u2", "total_m2",
            "p25_m2", "p50_m2", "p75_m2", "mean_m2", "max_m2",
            "main_p50_m2", "main_mean_m2", "main_total_m2",
            "bytes", "b_per_m2", "main_b_per_m2", "file"]
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])


def main():
    ours, ours_skip = collect_ours()
    official, off_skip = collect_official()

    write_csv(REPORTS / "r517_area_metrics_ours.csv", ours)
    write_csv(REPORTS / "r517_area_metrics_official.csv", official)

    # 池分布：重新解析聚合全部区 m²（供合并 P50）
    def pooled(rows):
        vals = []
        for r in rows:
            nav = nav_parser.parse_nav(r["file"])
            for a in nav["areas"]:
                dx = abs(a["se"][0] - a["nw"][0])
                dy = abs(a["se"][1] - a["nw"][1])
                vals.append(dx * dy * M2_PER_U2)
        vals.sort()
        return vals

    ours_pool = pooled(ours)
    off_pool = pooled(official)

    def pack(pool, rows):
        sm = group_stats(rows)
        return {
            "n_areas": len(pool),
            "p25": round(percentile(pool, 0.25), 3),
            "p50": round(percentile(pool, 0.50), 3),
            "p75": round(percentile(pool, 0.75), 3),
            "mean": round(sum(pool) / len(pool), 3) if pool else None,
            "max": round(max(pool), 3) if pool else None,
            "median_of_map_p50": sm["median_of_map_p50"],
            "median_of_map_mean": sm["median_of_map_mean"],
            "group_b_per_m2": sm["group_b_per_m2"],
            "group_main_b_per_m2": sm["group_main_b_per_m2"],
            "total_m2": sm["total_m2"],
            "total_bytes": sm["total_bytes"],
            "n_maps": len(rows),
        }

    o = pack(ours_pool, ours)
    f = pack(off_pool, official)

    # 写 summary.md（裁定 34：旧四套数已作废，不在新结论中复述/对照；目标 P50≤3m² 挂起）
    L = []
    L.append("# r517 区面积基线测量汇总（离线，单一产出脚本）\n")
    L.append("## 口径声明（矩形口径）")
    L.append("本报告全部数字为**矩形口径**：单区 = nw/se 轴对齐包围盒矩形投影 |dx|·|dy|（u²，nav_parser 无多边形角点），"
             "非鞋钉多边形/三角化可走面面积；1u=0.0254m，1u²=0.00064516m²；"
             "总可走面积=各区 m² 直接求和（相邻区可能重叠，为上界，不去重）；"
             "B/m² = NAV 文件字节数 ÷ 总可走面积 m²；百分位线性插值。")
    L.append("产出脚本（唯一）：`tool\\r517_area_metrics.py`（绝对路径："
             "C:\\Users\\<user>\\Documents\\agent-workspace\\default-workspace\\tool\\r517_area_metrics.py）；"
             "数据源：`reports\\r517_area_metrics_ours.csv` / `reports\\r517_area_metrics_official.csv`。")
    L.append("判据源：`reports\\r517_criteria.json`（区面积节），本脚本不写死任何阈值。\n")

    L.append("## 作废与挂起")
    L.append("- 历史给定四套数（官方 P50、我们 P50、最粗、双方 B/m²）**一律作废**，禁止作为判据或对照基准；"
             "作废清单与原因以 `r517_criteria.json` 区面积.作废数字 / 作废原因 为准，本报告不复述、不引用。")
    L.append("- 原目标「每区面积 P50 ≤3 m²」**挂起·不作判据**，待口径统一后另行裁定。\n")

    L.append(f"## 我们（_r517，正式纳入 {len(ours)} 图，矩形口径）")
    L.append(f"- 全部区合并池：区数 {o['n_areas']}，P25 {o['p25']} / P50 {o['p50']} / "
             f"P75 {o['p75']} / 均值 {o['mean']} / 最大 {o['max']} m²")
    L.append(f"- 各图 P50 的中位：{o['median_of_map_p50']} m²；各图均值的中位：{o['median_of_map_mean']} m²")
    L.append(f"- 分组 B/m²（全部区，总 {o['total_bytes']}B / {o['total_m2']}m²）：{o['group_b_per_m2']}；"
             f"主连通块口径：{o['group_main_b_per_m2']}\n")

    L.append(f"## 官方（战役图，纳入 {len(official)} 图，矩形口径）")
    L.append(f"- 全部区合并池：区数 {f['n_areas']}，P25 {f['p25']} / P50 {f['p50']} / "
             f"P75 {f['p75']} / 均值 {f['mean']} / 最大 {f['max']} m²")
    L.append(f"- 各图 P50 的中位：{f['median_of_map_p50']} m²；各图均值的中位：{f['median_of_map_mean']} m²")
    L.append(f"- 分组 B/m²（全部区，总 {f['total_bytes']}B / {f['total_m2']}m²）：{f['group_b_per_m2']}；"
             f"主连通块口径：{f['group_main_b_per_m2']}\n")

    L.append("## 口径说明")
    L.append("以上数字均由 nav_parser 的 nw/se 包围盒（矩形口径）推出；与腿 6 来源口径（按区数/按面积/分母）"
             "未对齐，腿 6 CSV 及口径定义本侧未拿到，无法逐条列差异；拿到后按同口径重算，"
             "不反推、不改算法去凑数。\n")

    L.append("## 排除清单（我们 _r517）")
    for p, why in ours_skip:
        L.append(f"- {p}（{why}）")
    L.append("\n## 排除清单（官方 20261210-2214）")
    for p, why in off_skip:
        L.append(f"- {p}（{why}）")

    (REPORTS / "r517_area_metrics_summary.md").write_text("\n".join(L), encoding="utf-8")

    print("OURS", o)
    print("OFFICIAL", f)


if __name__ == "__main__":
    main()
