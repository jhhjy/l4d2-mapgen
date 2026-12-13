# -*- coding: utf-8 -*-
"""
r521_lightslit_audit.py —— 透光缝（light slit）离线审计工具
（裁定 44 / 判据源 设计约束.透光缝：每层结构 ≥1 处，缝宽 0.8–2.0 m，朝向对准太阳方位 ±15°）

口径说明（先讲清楚判什么，再算）：
1. 「缝」的定义：两块世界刷在水平方向上被空档隔开，空档在竖直方向上有足够高度、在另一水平轴上有足够宽度，
   因此阳光可以从这个空档横向穿进来。只有这种「竖向开口」才算透光缝；
   两块刷上下叠（竖直空档）属于「天窗」，另算，不计入本判据。
2. 缝宽 = 两块刷包围盒在被隔开的那条轴上的空隙距离（单位 u，1 m = 39.3700787 u）。
3. 朝向 = 空档轴的 ±方向；太阳方位取 light_environment 的 yaw（本图 angles=0 0 0 → 方位 +X）。
   判定：空档轴与太阳水平方向的夹角 ≤ 15° 记为「对准太阳」。
4. 分层：按两块刷包围盒中点 z 落在哪一段（地面层 z ≤ 1664 u / 上层 z > 1664 u），
   与密度口径的地面层阈值保持一致，避免两套分层。

输出：JSON（默认打印到 stdout，可 -o 落盘），含每层命中清单与判据结论（不写 PASS/FAIL 之外的形容词）。
"""
import sys, json, math, argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from srctools import Keyvalues
from srctools.vmf import VMF as _VMF

M_PER_U = 0.0254                 # 1 u = 1 inch = 0.0254 m
U_PER_M = 1.0 / M_PER_U          # 39.3700787 u / m
SLIT_MIN_M, SLIT_MAX_M = 0.8, 2.0
SLIT_MIN_U = SLIT_MIN_M * U_PER_M   # 31.50 u
SLIT_MAX_U = SLIT_MAX_M * U_PER_M   # 78.74 u
GROUND_Z_MAX_U = 1664.0          # 与 r517_measure.GROUND_Z_MAX_U 同值
MIN_OVERLAP_U = 32.0             # 竖直/另一轴重叠至少 0.81 m，避免把细长饰条当成缝
ANGLE_TOL_DEG = 15.0             # 裁定 44：太阳方位 ±15°
SKIP_MATS = ("toolsskybox", "toolsnodraw", "nodraw")   # 密封壳与遮挡面不参与

def _mat_ok(brush):
    """一块刷只要有一面是实体材质就参与计算（防止整块 NODRAW 的空壳刷混入）。"""
    for side in brush.sides:
        m = (side.mat or "").lower()
        if m and not any(s in m for s in SKIP_MATS):
            return True
    return False

def _bbox(brush):
    """取包围盒。srctools 的 Solid.get_bbox() 既有返回 (mins, maxs) 元组的版本，
    也有返回带 .mins/.maxs 对象版本，这里两种都吃掉，避免版本差异把脚本搞死。"""
    b = brush.get_bbox()
    if isinstance(b, tuple):
        mn, mx = b[0], b[1]
        return (mn.x, mn.y, mn.z, mx.x, mx.y, mx.z)
    return (b.mins.x, b.mins.y, b.mins.z, b.maxs.x, b.maxs.y, b.maxs.z)

def _axis_gaps(boxes, axis, sun_yaw_deg):
    """在指定轴（0=X, 1=Y）上找被隔开的两块刷，返回命中清单。"""
    hit = []
    other = 1 - axis
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            # 统一成 a 在前、b 在后
            if a[3] > b[0]:
                a, b = b, a
            gap = b[axis] - a[axis + 3]
            if gap < SLIT_MIN_U or gap > SLIT_MAX_U:
                continue
            # 另一水平轴上的重叠长度
            ov_other = min(a[other + 3], b[other + 3]) - max(a[other], b[other])
            if ov_other < MIN_OVERLAP_U:
                continue
            # 竖直方向重叠高度（决定缝的"高度"，太矮不算透光通道）
            ov_z = min(a[5], b[5]) - max(a[2], b[2])
            if ov_z < MIN_OVERLAP_U:
                continue
            mid_z = 0.5 * ((a[2] + a[5]) * 0.5 + (b[2] + b[5]) * 0.5)
            layer = 0 if mid_z <= GROUND_Z_MAX_U else 1
            # 严格判据：两块在「另一水平轴」和「竖直轴」上的尺寸与重叠都要基本一致，
            # 说明它们本来就是同一堵墙/同一根梁被一道缝劈成两半，而不是转角相接或两个不同构件。
            # 这一步是为了把「门洞、走廊口、墙角」这类普通开口从「透光缝」里剔出去。
            ea_o, eb_o = a[other + 3] - a[other], b[other + 3] - b[other]
            ea_z, eb_z = a[5] - a[2], b[5] - b[2]
            strict = (ov_other >= 0.8 * min(ea_o, eb_o)) and (ov_z >= 0.8 * min(ea_z, eb_z))
            # 再加一道尺寸可比性：两块尺寸差超过 1.5 倍就不算「同一构件被劈开」，
            # 否则「小墙 + 一堵贯穿全图的外围墙」这种无关配对会被误判成缝。
            if min(ea_o, eb_o) > 0 and min(ea_z, eb_z) > 0:
                strict = strict and (max(ea_o, eb_o) / min(ea_o, eb_o) <= 1.5) \
                                  and (max(ea_z, eb_z) / min(ea_z, eb_z) <= 1.5)
            else:
                strict = False
            # 空档轴的水平朝向（取两块的连线方向，正方向）
            ang = 0.0 if axis == 0 else 90.0
            dev = abs(((ang - sun_yaw_deg + 180.0) % 360.0) - 180.0)   # 轴与太阳方位的最小夹角（轴双向）
            if dev > 90.0:
                dev = 180.0 - dev
            hit.append({
                "axis": "X" if axis == 0 else "Y",
                "gap_u": round(gap, 2),
                "gap_m": round(gap / U_PER_M, 3),
                "mid_z_u": round(mid_z, 1),
                "mid_z_m": round(mid_z * M_PER_U, 2),
                "layer": layer,
                "overlap_other_u": round(ov_other, 1),
                "overlap_z_u": round(ov_z, 1),
                "sun_dev_deg": round(dev, 2),
                "sun_aligned": dev <= ANGLE_TOL_DEG,
                "strict": strict,
                "a_id": a[6], "b_id": b[6],
                "a_xyz": [round(v, 1) for v in a[:6]],
                "b_xyz": [round(v, 1) for v in b[:6]],
            })
    return hit

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vmf")
    ap.add_argument("-o", "--out", default="")
    args = ap.parse_args()

    text = Path(args.vmf).read_text(encoding="utf-8", errors="replace")
    # allow_escapes=False：VMF 原文里反斜杠不当转义（与 r520_preflight 同一读法，避免路径被吃掉）
    vmf = _VMF.parse(Keyvalues.parse(text, flags={"allow_escapes": False}))

    # 太阳方位：light_environment 的 angles 第三位是 yaw（水平方位角，度）
    sun_yaw = 0.0
    for e in vmf.entities:
        if e["classname"] == "light_environment":
            try:
                ang = [float(v) for v in (e["angles"] or "0 0 0").split()]
                if len(ang) >= 2:
                    sun_yaw = ang[1]
            except Exception:
                sun_yaw = 0.0
            break

    boxes = []
    for brush in vmf.iter_wbrushes():
        if not _mat_ok(brush):
            continue
        b = _bbox(brush)
        # 只用有实体体积的刷（跳过零厚度的贴片）
        if b[3] - b[0] < 2.0 or b[4] - b[1] < 2.0 or b[5] - b[2] < 2.0:
            continue
        boxes.append(b + (int(brush.id if brush.id is not None else -1),))

    hits = _axis_gaps(boxes, 0, sun_yaw) + _axis_gaps(boxes, 1, sun_yaw)
    hits.sort(key=lambda h: (h["layer"], not h["strict"], not h["sun_aligned"], h["sun_dev_deg"], -h["overlap_z_u"]))

    per_layer = {0: [], 1: []}
    for h in hits:
        per_layer[h["layer"]].append(h)

    def verdict(layer):
        """逐层判定：严格命中里存在对准太阳的缝才算 OK。"""
        lst = per_layer[layer]
        strict = [h for h in lst if h["strict"]]
        aligned = [h for h in strict if h["sun_aligned"]]
        return {
            "layer": layer,
            "z_band_u": "z<=1664" if layer == 0 else "z>1664",
            "hits_loose": len(lst),
            "hits_strict": len(strict),
            "strict_sun_aligned": len(aligned),
            "max_overlap_z_u": max([h["overlap_z_u"] for h in strict], default=0.0),
            "judged": "OK" if aligned else "FAIL",
        }

    out = {
        "vmf": str(Path(args.vmf)),
        "brushes_considered": len(boxes),
        "sun_yaw_deg": sun_yaw,
        "slit_range_m": [SLIT_MIN_M, SLIT_MAX_M],
        "angle_tol_deg": ANGLE_TOL_DEG,
        "layers": [verdict(0), verdict(1)],
        "hits_total": len(hits),
        "hits": hits[:40],
    }
    js = json.dumps(out, ensure_ascii=False, indent=1)
    if args.out:
        Path(args.out).write_text(js, encoding="utf-8")
        print("已写", args.out)
        print(json.dumps(out["layers"], ensure_ascii=False))
        print("命中总数", len(hits), "参与计算的刷", len(boxes), "太阳方位", sun_yaw)
    else:
        print(js)

if __name__ == "__main__":
    main()
