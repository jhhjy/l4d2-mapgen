# -*- coding: utf-8 -*-
"""
r517_bsp_corpus.py —— 官方战役 BSP 全量道具统计（路侧研究底数）

为什么先跑这个：
  用户要求「先看大量视频/地图数据，最后再统一改」，不要单图试点就下结论。
  视频能看次序与观感，但量不准间距；官方 BSP 的实体块能给出精确坐标。
  本脚本一次扫全部官方 BSP，输出同族道具的：
    - 数量
    - 最近邻中位（判断「成组还是等距」）
    - 成簇数量、簇内件数中位、簇心间距中位（判断「簇与簇留多大空档」）
  结果写 CSV，供后续跨图对比与规则提炼。

用法：
  py -3 r517_bsp_corpus.py --dir <BSP目录> --out <CSV路径>

纪律：
  - 只读 BSP，不改任何文件；
  - 模型族按完整模型路径统计，不合并相似名；
  - 数量 <3 的族不参与间距统计，避免中位数失真。
"""
import argparse
import collections
import csv
import glob
import os
import statistics

from srctools.bsp import BSP

# 1 个 Source 单位 = 1 英寸 = 0.0254 米（玩家身高 72u≈1.83m 可反证）
U_TO_M = 0.0254


def vec2(origin):
    """把 "x y z" 转成 (x, y)；坐标缺失或异常返回 None。"""
    try:
        x, y, _z = [float(v) for v in origin.split()]
        return x, y
    except Exception:
        return None


def nn_median(points):
    """同族最近邻距离中位数；点太少返回空值。"""
    if len(points) < 3:
        return None
    vals = []
    for i, (x, y) in enumerate(points):
        best = float("inf")
        for j, (x2, y2) in enumerate(points):
            if i == j:
                continue
            d = ((x - x2) ** 2 + (y - y2) ** 2) ** 0.5
            if d < best:
                best = d
        if best < float("inf"):
            vals.append(best)
    return statistics.median(vals) if vals else None


def cluster_stats(points, link=220.0):
    """按 220u 连接阈值做并查集聚类，返回 (簇数, 簇内件数中位, 簇心间距中位)。

    220u≈5.6m：小于一个典型战斗掩体组的尺度，能把「成组摆放」与「等距长龙」区分开。
    """
    n = len(points)
    if n < 6:
        return None, None, None
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for i in range(n):
        for j in range(i + 1, n):
            if ((points[i][0] - points[j][0]) ** 2 +
                    (points[i][1] - points[j][1]) ** 2) ** 0.5 <= link:
                union(i, j)

    groups = collections.defaultdict(list)
    for i, p in enumerate(points):
        groups[find(i)].append(p)
    sizes = [len(v) for v in groups.values()]
    cents = [(sum(x for x, _ in v) / len(v), sum(y for _, y in v) / len(v))
             for v in groups.values()]
    gaps = []
    for i, (x, y) in enumerate(cents):
        best = float("inf")
        for j, (x2, y2) in enumerate(cents):
            if i == j:
                continue
            d = ((x - x2) ** 2 + (y - y2) ** 2) ** 0.5
            if d < best:
                best = d
        if best < float("inf"):
            gaps.append(best)
    return (len(groups), statistics.median(sizes) if sizes else None,
            statistics.median(gaps) if gaps else None)


def scan_one(path):
    """扫一张 BSP，返回该图的道具行列表。"""
    bsp = BSP(path)
    ents = list(bsp.ents.entities)
    by_model = collections.defaultdict(list)
    cls_of = {}
    for e in ents:
        model = e.get("model", "")
        if not model:
            continue
        cn = e.get("classname", "")
        if cn not in ("prop_static", "prop_physics", "prop_dynamic"):
            continue
        p = vec2(e.get("origin", ""))
        if p:
            by_model[model].append(p)
            cls_of[model] = cn

    rows = []
    map_name = os.path.splitext(os.path.basename(path))[0]
    for model, pts in by_model.items():
        n = len(pts)
        nn = nn_median(pts)
        cl_n, cl_size, cl_gap = cluster_stats(pts)
        rows.append({
            "map": map_name,
            "class": cls_of[model],
            "model": model,
            "count": n,
            "nn_median_u": "" if nn is None else round(nn, 1),
            "nn_median_m": "" if nn is None else round(nn * U_TO_M, 2),
            "clusters": "" if cl_n is None else cl_n,
            "cluster_size_median": "" if cl_size is None else cl_size,
            "cluster_gap_median_u": "" if cl_gap is None else round(cl_gap, 1),
            "cluster_gap_median_m": "" if cl_gap is None else round(cl_gap * U_TO_M, 2),
        })
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="存放官方 BSP 的目录")
    ap.add_argument("--out", required=True, help="输出 CSV 路径")
    args = ap.parse_args()

    paths = sorted(glob.glob(os.path.join(args.dir, "*.bsp")))
    if not paths:
        raise SystemExit("目录下没有 BSP：%s" % args.dir)

    all_rows = []
    for p in paths:
        try:
            rows = scan_one(p)
        except Exception as exc:
            # 单图失败不影响全量；把错误写进 stderr 便于复查
            print("SKIP %s -> %s" % (os.path.basename(p), exc))
            continue
        all_rows.extend(rows)
        print("OK %-28s props=%d" % (os.path.basename(p), len(rows)))

    fields = ["map", "class", "model", "count", "nn_median_u", "nn_median_m",
              "clusters", "cluster_size_median", "cluster_gap_median_u",
              "cluster_gap_median_m"]
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=fields)
        w.writeheader()
        for r in all_rows:
            w.writerow(r)
    print("写出 %d 行 -> %s" % (len(all_rows), args.out))


if __name__ == "__main__":
    main()
