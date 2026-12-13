# -*- coding: utf-8 -*-
# =============================================================================
# r517_measure.py —— R517 阶段的**唯一**密度/高差/主连通测量口径（固化版）
#
# 为什么要有这个文件：
#   此前设计期几何投影（VMF 原语矩形并集）与编译后 BSP 实测是两套数，差值约
#   6–8 个百分点（例：canyon 设计期 56.63% vs 编译后 BSP 实测 50.48%）。
#   2026-12-12 用户裁定：**密度口径以「编译后 BSP 实测」为唯一口径**，设计期投影
#   只作参考；接入生成器前必须把测量函数固化，禁止再用两套数比较。
#   因此本模块成为唯一实现，探针脚本 r517_relief_probe.py 与后续生成器侧校验
#   一律 import 本模块，不再各自实现一遍。
#
# 三项测量：
#   1) z_span_m        非 tools 面顶点的原始包围盒高度差（整图几何高差）
#   2) walk_density_pct 16u 栅格 + 向下射线代理的“几何可走面积”占 200×200 m 的比例
#   3) main_conn_pct   NAV 主连通比例（最大连通块区域数 / 总区域数），沿用
#                      r494_nav_conn_audit.audit_one()，不另写一套连通算法
#
# 2026-12-12 裁定 6：起点由固定 1000 改为动态。
# 原因：固定起点 1000u 是按旧地形（最高 590u）校准的；R-P2b 地形基准偏移后台面
# 1024/1280/1536、侧壁到 1624u，全部高于 1000，射线起点落在实心体积内、到不了顶面，
# 密度代理把整段地形读成“无覆盖”（实测 31.77%  vs 旧 57.54%）。改为：
#   射线起点 = 该图非 tools 面最高 z + 200u；下探行程 = (z_max - z_min) + 200u（覆盖全跨度）。
# 16u 步距、cos40° 可走判据、200×200m 分母一律不动（裁定 6 明令）。
#
# 单位口径（已被用户反承认错并固定）：1 u = 1 inch = 0.0254 m；1 m = 39.3700787 u。
#
# 命令：
#   py -3 tool\r517_measure.py <bsp路径> [--nav <nav路径>] [--json 输出路径]
#
# 本文件所有函数带中文注释。
# =============================================================================

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 口径常量（唯一真源；其它脚本一律从这里 import，不许再抄一份）
# ---------------------------------------------------------------------------
U_PER_M = 39.3700787          # 1 m = 39.3700787 u
M_PER_U = 0.0254              # 1 u = 0.0254 m
HALF = 3937.0                 # 探针脚印 ±100 m（7874u 边长）
FOOTPRINT_AREA_M2 = 200.0 * 200.0   # 密度分母 40000 m²

# 可走判据：面法线 Z 分量 > cos(40°) 视为 ≤40° 可走坡面；48–55° 陡坡不计入。
WALK_NZ_MIN = math.cos(math.radians(40.0))   # ≈0.7660
CELL_U = 16.0                 # 密度栅格步长（u）（裁定 6：不动）
# 以下两个固定值为旧口径遗留，仅作历史参考；裁定 6 起起点/行程改为逐图动态计算，
# 不再使用固定 1000 / 1300（见 walk_density 内 DYNAMIC_START 说明）。
DROP_START_Z = 1000.0         # 【旧·已弃用】固定射线起点（u）
DROP_MAX_T = 1300.0           # 【旧·已弃用】固定射线最长行程（u）
DYNAMIC_START_MARGIN = 200.0  # 【裁定 6】起点抬高余量（u）：起点 = z_max + 200
DYNAMIC_TRAVEL_MARGIN = 200.0 # 【裁定 6】下探余量（u）：行程 = (z_max - z_min) + 200

# 【R-P5 裁定（密度登记口径）】地面层/上层命中分层阈值（u，世界坐标绝对值）。
# 向下射线首个命中面的 z ≤ GROUND_Z_MAX_U 记为「地面层」，高于此记为「上层楼板/屋顶」。
# 阈值 1664 u 来自 T 腿接管实测（relief 基准 1024、侧壁到 ~1624，取 1664 留余量），
# 与 r517_takeover_a 的登记口径一致：地面层 z≤1664 计 73.91%，上层命中 24.13%。
GROUND_Z_MAX_U = 1664.0

_OUT_ROOT_DEFAULT = Path(r"D:\L4D2_Work\_r517\relief")


def z_span(bsp) -> dict:
    """Z 跨度：只统计非 tools 面（排除天幕笼/埋地填方体）的顶点原始包围盒。"""
    zs = []
    for face in bsp.faces:
        mat = (face.texinfo.mat or "").casefold()
        if mat.startswith("tools/"):
            continue
        for e in face.edges:
            zs.append(e.a[2])
            zs.append(e.b[2])
    if not zs:
        return {"z_min_m": None, "z_max_m": None, "z_span_m": None}
    return {
        "z_min_m": round(min(zs) * M_PER_U, 3),
        "z_max_m": round(max(zs) * M_PER_U, 3),
        "z_span_m": round((max(zs) - min(zs)) * M_PER_U, 3),
    }


def walk_density(bsp, center=(0.0, 0.0)) -> dict:
    # 【R-P5 裁定14】center=(cx0,cy0)：密度探针窗口中心（默认原点，向后兼容）；
    # 首图按新口径取 NAV 质心为窗口中心，其余口径（16u 步距/cos40°/200×200m 分母）不动。
    cx0, cy0 = float(center[0]), float(center[1])
    """几何可走密度：16u 栅格中心向下打射线，首个命中面 n.z>cos40° 记可走。

    【裁定 6 动态起点】起点 = 该图非 tools 面最高 z + 200u；
    行程上限 = (z_max - z_min) + 200u，保证从最高点以上一直下探到最低面。
    16u 步距 / cos40° 判据 / 200×200m 分母不变。

    实现为“朝上候选面扇形三角化 + 128u 分桶 + 本格邻格求交”，避免全量三角扫描。
    注意：tools/* 材质面（天幕、toolsnodraw 填方体）**不进候选**，与设计意图一致
    （山体/填方属“非可走体量”）。但 nav_generate 并不认材质，仍可能在这些顶面
    布区域——这会导致“密度口径排除、NAV 口径包含”的差值，属已知口径差，
    详见 reports\r517_learn_relief_probe.md。
    """
    BUCKET = 128.0
    buckets: dict = {}
    # 【裁定 6】在候选面收集阶段顺带统计非 tools 面的 z_min/z_max，供动态起点/行程使用
    face_z_min = None
    face_z_max = None
    for face in bsp.faces:
        mat = (face.texinfo.mat or "").casefold()
        if mat.startswith("tools/"):
            continue
        for e in face.edges:
            for zv in (e.a[2], e.b[2]):
                if face_z_min is None or zv < face_z_min:
                    face_z_min = zv
                if face_z_max is None or zv > face_z_max:
                    face_z_max = zv
        n = face.plane.normal
        if n.z <= WALK_NZ_MIN:
            continue
        verts = [tuple(e.a) for e in face.edges] + [tuple(face.edges[-1].b)]
        for k in range(1, len(verts) - 1):
            tri = (verts[0], verts[k], verts[k + 1])
            bx0 = int(math.floor(min(v[0] for v in tri) / BUCKET))
            bx1 = int(math.floor(max(v[0] for v in tri) / BUCKET))
            by0 = int(math.floor(min(v[1] for v in tri) / BUCKET))
            by1 = int(math.floor(max(v[1] for v in tri) / BUCKET))
            for bx in range(bx0, bx1 + 1):
                for by in range(by0, by1 + 1):
                    buckets.setdefault((bx, by), []).append((tri, n))

    # 【裁定 6】动态射线参数：起点高于全图最高面 200u，行程覆盖全高差再留 200u 余量；
    # 无候选面（空图）时退回 0，避免除零。
    if face_z_max is None:
        start_z = 0.0
        max_t = 0.0
    else:
        start_z = face_z_max + DYNAMIC_START_MARGIN
        max_t = (face_z_max - (face_z_min or 0.0)) + DYNAMIC_TRAVEL_MARGIN

    def _cross2(o_, a_, b_):
        """二维叉积（点在三角形内判定用）。"""
        return (a_[0] - o_[0]) * (b_[1] - o_[1]) - (a_[1] - o_[1]) * (b_[0] - o_[0])

    gw = int(math.ceil(2 * HALF / CELL_U))
    covered = 0
    ground_cells = 0   # 【R-P5 密度分层】命中面 z ≤ GROUND_Z_MAX_U 的地面层格数
    upper_cells = 0    # 【R-P5 密度分层】命中面 z > GROUND_Z_MAX_U 的上层楼板/屋顶格数
    for iy in range(gw):
        cy = cy0 - HALF + (iy + 0.5) * CELL_U
        by = int(math.floor(cy / BUCKET))
        for ix in range(gw):
            cx = cx0 - HALF + (ix + 0.5) * CELL_U
            bx = int(math.floor(cx / BUCKET))
            best_t = None
            for dbx in (-1, 0, 1):
                for dby in (-1, 0, 1):
                    for tri, nv in buckets.get((bx + dbx, by + dby), ()):
                        denom = -nv[2]
                        if abs(denom) < 1e-6:
                            continue
                        plane_d = float(nv[0] * tri[0][0] + nv[1] * tri[0][1]
                                        + nv[2] * tri[0][2])
                        # 【裁定 6】起点改用动态 start_z，行程上限改用动态 max_t
                        tval = (plane_d - (nv[0] * cx + nv[1] * cy
                                          + nv[2] * start_z)) / denom
                        if tval <= 1e-3 or tval > max_t:
                            continue
                        c1 = _cross2((cx, cy), tri[0][:2], tri[1][:2])
                        c2 = _cross2((cx, cy), tri[1][:2], tri[2][:2])
                        c3 = _cross2((cx, cy), tri[2][:2], tri[0][:2])
                        if not ((c1 >= -1e-3 and c2 >= -1e-3 and c3 >= -1e-3) or
                                (c1 <= 1e-3 and c2 <= 1e-3 and c3 <= 1e-3)):
                            continue
                        if best_t is None or tval < best_t:
                            best_t = tval
            if best_t is not None:
                covered += 1
                # 射线竖直下探：命中点 z = 起点 z − 下行距离 t；按阈值分地面/上层
                hit_z = start_z - best_t
                if hit_z <= GROUND_Z_MAX_U:
                    ground_cells += 1
                else:
                    upper_cells += 1

    area_m2 = covered * CELL_U * CELL_U * M_PER_U * M_PER_U
    ground_area_m2 = ground_cells * CELL_U * CELL_U * M_PER_U * M_PER_U
    upper_area_m2 = upper_cells * CELL_U * CELL_U * M_PER_U * M_PER_U
    return {
        "walk_cells": covered,
        "total_cells": gw * gw,
        "walk_area_m2": round(area_m2, 1),
        "walk_density_pct": round(area_m2 / FOOTPRINT_AREA_M2 * 100.0, 2),
        # 【R-P5 密度分层登记】地面层值（z≤1664，分母 40000 m²）与上层命中占比
        "ground_cells": ground_cells,
        "upper_cells": upper_cells,
        "ground_layer_density_pct": round(ground_area_m2 / FOOTPRINT_AREA_M2 * 100.0, 2),
        "upper_layer_density_pct": round(upper_area_m2 / FOOTPRINT_AREA_M2 * 100.0, 2),
        "upper_hit_ratio_pct": round(upper_cells / covered * 100.0, 2) if covered else 0.0,
        # 【裁定 6】动态口径留痕：本次实际使用的起点 z 与行程上限（u）
        "ray_start_z": round(start_z, 1),
        "ray_max_t": round(max_t, 1),
    }


def nav_main_con(pct_nav: str) -> dict:
    """NAV 主连通：沿用 r494_nav_conn_audit.audit_one()，只取比例与块数，不另写算法。

    audit_one 返回字段（见 r494_nav_conn_audit.py 125–146 行）：
      areas 总区域数 / components 连通块数 / main_share 最大块占比(0–1)
      outside_main 非常规区域数 / ladders 梯子数 / detail 各块明细
    """
    tool_dir = Path(__file__).resolve().parent
    if str(tool_dir) not in sys.path:
        sys.path.insert(0, str(tool_dir))
    import r494_nav_conn_audit as audit   # 延迟导入：只有要测 NAV 时才需要

    r = audit.audit_one(pct_nav)
    if r.get("error"):
        return {"main_conn_pct": None, "nav_error": r["error"]}
    areas = int(r["areas"])
    share = float(r["main_share"])
    return {
        "nav_areas": areas,
        "nav_comps": int(r["components"]),
        "nav_main_areas": areas - int(r["outside_main"]),
        "main_conn_pct": round(share * 100.0, 2),
        "nav_outside_areas": int(r["outside_main"]),
    }


def measure(bsp_path: str, nav_path: str | None = None, center=(0.0, 0.0)) -> dict:
    """三项一起测：Z 跨度 / 可走密度 / NAV 主连通（没有 nav 文件时该项记 missing）。
    center：密度探针窗口中心（R-P5 新口径取 NAV 质心）。"""
    from srctools.bsp import BSP

    p = Path(bsp_path)
    rec = {"bsp": str(p), "bsp_bytes": p.stat().st_size if p.exists() else 0}
    rec["density_center_u"] = [round(float(center[0]), 1), round(float(center[1]), 1)]
    if not p.exists():
        rec.update(z_span_m=None, walk_density_pct=None, main_conn_pct="missing:no_bsp")
        return rec
    bsp = BSP(str(p))
    rec.update(z_span(bsp))
    rec.update(walk_density(bsp, center))
    if nav_path and Path(nav_path).exists():
        rec.update(nav_main_con(nav_path))
        rec["nav"] = str(nav_path)
        rec["nav_bytes"] = Path(nav_path).stat().st_size
    else:
        rec.update(main_conn_pct="missing:no_nav")
    return rec


def main(argv=None) -> int:
    """命令行入口：单张 BSP（可带 NAV）出三项实测。"""
    ap = argparse.ArgumentParser(description="R517 唯一测量口径：Z 跨度/密度/主连通")
    ap.add_argument("bsp", help="BSP 路径")
    ap.add_argument("--nav", default=None, help="同名 NAV 路径（可选）")
    ap.add_argument("--cx", type=float, default=0.0, help="密度窗口中心 X（u，R-P5 新口径取 NAV 质心）")
    ap.add_argument("--cy", type=float, default=0.0, help="密度窗口中心 Y（u）")
    ap.add_argument("--json", dest="json_out", default=None, help="结果 JSON 输出路径")
    args = ap.parse_args(argv)

    rec = measure(args.bsp, args.nav, (args.cx, args.cy))
    text = json.dumps(rec, ensure_ascii=False, indent=1)
    print(text)
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
