# -*- coding: utf-8 -*-
"""
r517_five_families_stats.py —— 五族同族统计（口径对齐 r517_bsp_corpus.py）

做什么：
  在 23 张官方关卡 BSP 里，把同一族（sign/planter/railing 等）道具的实例
  按图归集，复用既有脚本的 nn_median（同族最近邻中位）与 cluster_stats
  （220u 并查集成簇、簇内件数中位、簇心间距中位），产出：
    1) r517_bsp_prop_corpus_ext.csv —— 列与原语料完全一致，末尾加 family_tag；
    2) 家庭级汇总（总数/出现图数/最近邻中位/簇心间距中位/簇内件数中位），
       供 r517_bsp_five_families.md 引用。

口径对齐说明：
  - nn_median / cluster_stats / U_TO_M 直接 import 自 r517_bsp_corpus.py，
    不另写算法，保证阈值（220u）、样本门槛（nn≥3、簇≥6）与原表一致；
  - 每个 map×family 一行：把该图该族全部实例的 x/y 平面点集送入函数；
  - family 级最近邻中位 = 各图 nn_median 的中位（跨图坐标不连通，不做跨图配对）；
  - family 级簇心间距/簇内件数中位 = 各图对应值的中位。

纪律：只读 BSP；不覆盖原 CSV；临时汇总落 D 盘。
"""
import collections
import csv
import json
import os
import statistics
import sys

# 让脚本无论从哪个目录启动都能 import 同目录的既有模块
TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOL_DIR)

from r517_bsp_corpus import nn_median, cluster_stats, U_TO_M  # 既有统计函数，直接复用
from r517_five_families_scan import match_family, LEVELS, BSP_DIR, CLASSES

# 报告产物与临时位置
REPORT_DIR = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports"
EXT_CSV = os.path.join(REPORT_DIR, "r517_bsp_prop_corpus_ext.csv")
V2_CSV = os.path.join(REPORT_DIR, "r517_bsp_prop_corpus_v2.csv")
SUMMARY_JSON = r"D:\L4D2_Work\_r517\five_families\five_families_summary.json"

# 原语料列序（必须与 r517_bsp_prop_corpus.csv 逐个一致）
ORIG_FIELDS = ["map", "class", "model", "count",
               "nn_median_u", "nn_median_m",
               "clusters", "cluster_size_median",
               "cluster_gap_median_u", "cluster_gap_median_m"]
FAMILY_ORDER = ["sandbag", "streetlight", "sign", "planter", "railing"]


def scan_level_points(path: str):
    """扫一张 BSP，按族归集点集；返回 (fam_pts, fam_cls, fam_models)。"""
    from srctools.bsp import BSP
    bsp = BSP(path)
    fam_pts = collections.defaultdict(list)      # family -> [(x, y), ...]
    fam_cls = collections.defaultdict(set)       # family -> classname 集合
    fam_models = collections.defaultdict(set)    # family -> model 路径集合
    for e in bsp.ents.entities:
        cn = e.get("classname", "")
        if cn not in CLASSES:
            continue
        model = e.get("model", "")
        if not model:
            continue
        fam = match_family(model)
        if not fam:
            continue
        try:
            x, y, _z = [float(v) for v in e.get("origin", "").split()]
        except Exception:
            continue
        fam_pts[fam].append((x, y))
        fam_cls[fam].add(cn)
        fam_models[fam].add(model)
    return fam_pts, fam_cls, fam_models


def main():
    # 1) 逐张扫描 23 关，记录成功/失败（逐张可核）
    level_rows = []     # (map_name, fam, pts, cls_set, model_set)
    failed, missing = [], []
    for name in LEVELS:
        path = os.path.join(BSP_DIR, name + ".bsp")
        if not os.path.exists(path):
            missing.append(name)
            print("MISSING %s" % name)
            continue
        try:
            fam_pts, fam_cls, fam_models = scan_level_points(path)
            print("OK   %-28s families=%s" %
                  (name, {k: len(v) for k, v in fam_pts.items()}))
        except Exception as exc:
            failed.append((name, repr(exc)))
            print("FAIL %-28s %s" % (name, exc))
            continue
        for fam, pts in fam_pts.items():
            level_rows.append((name, fam, pts,
                               fam_cls[fam], fam_models[fam]))

    # 2) 逐 map×family 计算行（与原表同函数、同口径）
    ext_rows = []
    # family 级累加器
    agg = {f: {"total": 0, "maps": 0, "nn_vals": [], "gap_vals": [],
               "size_vals": [], "contrib_maps": []}
           for f in FAMILY_ORDER}

    for map_name, fam, pts, cls_set, model_set in level_rows:
        n = len(pts)
        nn = nn_median(pts)
        cl_n, cl_size, cl_gap = cluster_stats(pts)
        row = {
            "map": map_name,
            "class": ";".join(sorted(cls_set)),
            "model": ";".join(sorted(model_set)),
            "count": n,
            "nn_median_u": "" if nn is None else round(nn, 1),
            "nn_median_m": "" if nn is None else round(nn * U_TO_M, 2),
            "clusters": "" if cl_n is None else cl_n,
            "cluster_size_median": "" if cl_size is None else cl_size,
            "cluster_gap_median_u": "" if cl_gap is None else round(cl_gap, 1),
            "cluster_gap_median_m": "" if cl_gap is None else round(cl_gap * U_TO_M, 2),
            "family_tag": fam,
        }
        ext_rows.append(row)

        # 3) 汇入 family 级汇总
        agg[fam]["total"] += n
        agg[fam]["maps"] += 1
        agg[fam]["contrib_maps"].append(map_name)
        if nn is not None:
            agg[fam]["nn_vals"].append(nn)
        if cl_n is not None:
            agg[fam]["size_vals"].append(cl_size)
            if cl_gap is not None:
                agg[fam]["gap_vals"].append(cl_gap)

    # 4) 写 ext.csv（原列 + family_tag）
    os.makedirs(REPORT_DIR, exist_ok=True)
    with open(EXT_CSV, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=ORIG_FIELDS + ["family_tag"])
        w.writeheader()
        for r in ext_rows:
            w.writerow(r)

    # 5) 汇总 family 级数值（中位），落 D 盘 JSON 供 MD 引用
    summary = {}
    for fam in FAMILY_ORDER:
        a = agg[fam]
        summary[fam] = {
            "total": a["total"],
            "maps": a["maps"],
            "contrib_maps": a["contrib_maps"],
            "nn_median_u": statistics.median(a["nn_vals"]) if a["nn_vals"] else None,
            "nn_median_m": (statistics.median(a["nn_vals"]) * U_TO_M
                            if a["nn_vals"] else None),
            "gap_median_u": statistics.median(a["gap_vals"]) if a["gap_vals"] else None,
            "gap_median_m": (statistics.median(a["gap_vals"]) * U_TO_M
                             if a["gap_vals"] else None),
            "size_median": statistics.median(a["size_vals"]) if a["size_vals"] else None,
            "nn_samples": len(a["nn_vals"]),
            "gap_samples": len(a["gap_vals"]),
            "size_samples": len(a["size_vals"]),
        }
    os.makedirs(os.path.dirname(SUMMARY_JSON), exist_ok=True)
    with open(SUMMARY_JSON, "w", encoding="utf-8") as fp:
        json.dump(summary, fp, ensure_ascii=False, indent=2)

    # 6) 合并视图 v2：原表全量行 + ext 行（原表只读，不改动）
    with open(V2_CSV, "w", encoding="utf-8-sig", newline="") as fp:
        writer = None
        # 先写原表全部行（保持原列序，无 family_tag 留空）
        with open(os.path.join(REPORT_DIR, "r517_bsp_prop_corpus.csv"),
                  "r", encoding="utf-8-sig", newline="") as src:
            reader = csv.DictReader(src)
            writer = csv.DictWriter(fp, fieldnames=ORIG_FIELDS + ["family_tag"])
            writer.writeheader()
            for r in reader:
                writer.writerow({k: r.get(k, "") for k in ORIG_FIELDS} |
                                 {"family_tag": ""})
        # 再追加 ext 行
        for r in ext_rows:
            writer.writerow(r)

    # 7) 控制台汇报
    print("\n===== family 级汇总 =====")
    for fam in FAMILY_ORDER:
        s = summary[fam]
        print("%s: 总数=%d 出现图数=%d nn样本=%d gap样本=%d size样本=%d" %
              (fam, s["total"], s["maps"], s["nn_samples"],
               s["gap_samples"], s["size_samples"]))
    print("\n扫描：成功 %d / 失败 %d / 缺失 %d；ext 行 %d" %
          (len(LEVELS) - len(failed) - len(missing), len(failed), len(missing),
           len(ext_rows)))
    if failed:
        print("失败清单：", failed)
    if missing:
        print("缺失清单：", missing)


if __name__ == "__main__":
    main()
