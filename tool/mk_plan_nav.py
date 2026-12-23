# -*- coding: utf-8 -*-
"""按 .nav 自动生成 36 机位实拍计划（6 站 × 6 向）。

为什么需要这个脚本：
    b1 的固定计划（plan_v6_b1.json）是照首图 golden_medium（城市）坐标手写的，
    换到 metro / island / farm / maze 上，机位经常落在墙里或图外——
    metro_c3 的 D4_r（-4425,-1062.5,253）整屏全黑，就是机位在实体里。
    这里改为从该图自己的 .nav 里挑 6 个真实可走区域，保证机位一定在几何内部。

取点规则（简单可复核，不做聚类）：
    ① 读 .nav 全部区域，算中心点；过滤面积 < 120×120 的碎条（站台缝/门框爬梯）；
    ② 第一个站取离地图质心最近的可走区（通常是站厅/路口）；
    ③ 之后每次取"离已选站点最远"的可走区（最远点采样），6 个站均匀铺开；
    ④ 站点高度 = 区域面 z + 64（眼睛高度，与计划老口径一致）。

方向口径与老计划一致：前/左/后/右 = yaw 0/90/180/270、pitch 4；上 = pitch -45；下 = pitch 60。
"""
import argparse
import json
import math
import os
import sys

# 优先复用旧的 navtool；R616 清理掉 _r526 后自动回退到仓库自带的 nav_parser，
# 两者返回的区域字段都含 nw/se，pick_stations 无需区分来源。
try:
    sys.path.insert(0, r"D:\L4D2_Work\_r526\navtool")
    import navtool  # noqa: E402
except ImportError:
    navtool = None
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from nav_parser import parse_nav as _parse_nav_repo  # noqa: E402


def area_center(a):
    """区域中心：nw/se 对角两点取中，z 取两点均值（nav 的 z 是地面高度）。"""
    x = (a["nw"][0] + a["se"][0]) / 2.0
    y = (a["nw"][1] + a["se"][1]) / 2.0
    z = (a["nw"][2] + a["se"][2]) / 2.0
    w = abs(a["se"][0] - a["nw"][0])
    h = abs(a["se"][1] - a["nw"][1])
    return x, y, z, w, h


def pick_stations(nav_path, n=6, min_size=120.0):
    if navtool is not None:
        header, areas, _nbytes = navtool.parse_nav(nav_path)
    else:
        # 仓库解析器返回字典：header/areas/bytes，适配成旧三元组接口。
        _nav = _parse_nav_repo(nav_path)
        header, areas, _nbytes = _nav["header"], _nav["areas"], _nav["bytes"]
    pts = []
    for a in areas:
        x, y, z, w, h = area_center(a)
        if w < min_size or h < min_size:
            continue
        pts.append((x, y, z))
    if len(pts) < n:
        raise SystemExit("可走区域不足：%d 个（需要 %d）" % (len(pts), n))
    # 排除"密封壳空腔"里的地面：metro 在地图外包了一层 nodraw 厚壳（治泄漏、让 vvis 能出 .prt），
    # 壳内腔在轨床下 -1024 处也成了可走面，nav_generate 会照着它铺一圈区域（实测 90 块），
    # 这些"假地面"在图最外圈，最远点采样一定先挑它们，拍出来是纯黑。
    # 判据：把 z 按 64 分桶，若最大桶占比 ≥60%（说明是一层平整主地面），只保留主地面 ±256 的区域；
    # 否则（地形起伏大）不筛，交给最远点采样。
    import collections as _c
    bins = _c.Counter(round(p[2] / 64.0) * 64 for p in pts)
    ztop, zcnt = bins.most_common(1)[0]
    if zcnt >= 0.60 * len(pts):
        kept = [p for p in pts if abs(p[2] - ztop) <= 256.0]
        if len(kept) >= n:
            pts = kept
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    # 第 1 站：离质心最近
    first = min(pts, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)
    chosen = [first]
    # 其余：最远点采样
    while len(chosen) < n:
        best, bestd = None, -1.0
        for p in pts:
            d = min((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 for q in chosen)
            if d > bestd:
                best, bestd = p, d
        chosen.append(best)
    return header, chosen, len(areas)


def build_plan(nav_path, vmf_path, out_path, n=6):
    header, stations, nareas = pick_stations(nav_path, n)
    dirs = [
        ("前", 0.0, 4.0), ("左", 90.0, 4.0), ("后", 180.0, 4.0),
        ("右", 270.0, 4.0), ("上", 0.0, -45.0), ("下", 0.0, 60.0),
    ]
    cams = []
    no = 1
    for i, (x, y, z) in enumerate(stations, 1):
        tag = "D%d_01" % i
        for (dn, yaw, pitch) in dirs:
            cams.append({
                "pvc": "pvc_%s_%s" % (tag, {"前": "f", "左": "l", "后": "b", "右": "r", "上": "u", "下": "d"}[dn]),
                "dim": "D%d" % i, "tag": tag, "dir": dn,
                "origin": [round(x, 1), round(y, 1), round(z + 64.0, 1)],
                "fov": 75.0, "pitch": pitch, "yaw": yaw,
                "angles": [pitch, yaw, 0.0], "global_no": no,
            })
            no += 1
    plan = {
        "meta": {
            "map": os.path.splitext(os.path.basename(vmf_path or nav_path))[0],
            "generator": "mk_plan_nav_v1",
            "fov": 75.0, "resolution": "1280 720",
            "vhalf_deg": 23.346, "hhalf_deg": 37.5, "cam_height_u": 64,
            "nav": nav_path, "vmf": vmf_path,
            "nav_areas_total": nareas,
            "criteria": {"points": n, "dirs_per_point": 6, "total_shots": n * 6,
                         "dir_order": [d[0] for d in dirs]},
        },
        "cameras": cams,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)
    print("plan=%s stations=%d cams=%d" % (out_path, len(stations), len(cams)))
    for i, (x, y, z) in enumerate(stations, 1):
        print("  D%d (%.1f, %.1f, %.1f)" % (i, x, y, z))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nav", required=True)
    ap.add_argument("--vmf", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stations", type=int, default=6)
    a = ap.parse_args()
    build_plan(a.nav, a.vmf, a.out, a.stations)


if __name__ == "__main__":
    main()
