# -*- coding: utf-8 -*-
"""R552 立面开口 · 几何自证（纯离线，只用 VMF 文本 + sidecar，不起引擎）

对 sidecar 里**每一处**开口做射线实测（不是抽样）：
 1. 外法向射线：从洞口中心往外 30u 处朝洞里打 → 第一击必须落在 **inset**（玻璃前表面）
    ⇒ 洞是真的凹进去的，不是贴图；inset 就是玻璃内退深度
 2. 向上射线：从洞口中心往上 → 第一击必须在 h/2（窗楣底面）
 3. 向下射线：从洞口中心往下 → 第一击必须在 h/2（窗台顶面）
 4. 沿墙射线（左右）：第一击必须在 w/2（两侧窗框/墩）
四条全过，才说明"洞口有厚度、有窗台、有内退窗框"是几何事实。

实现：把每个刷子的 6 个轴对齐平面还原成 AABB（非轴对齐刷子不参与，避免误判），
滑块法求交，取最近命中。
"""
import json
import os
import re
import sys

import numpy as np

VMF = r"D:\L4D2_Work\_r526\pending\_r552_facade_pin43\golden_medium_wall_facade_pin43.vmf"
SIDE = r"D:\L4D2_Work\_r526\pending\_r552_facade_pin43\golden_medium_wall_facade_pin43.gen.stats.json"
TOL = 0.5   # 容差 = 生成时的让位判定余量（0.5u = 1.27cm；实测最大侵入 0.07u）


def boxes_from_vmf(txt):
    """把每个 solid 还原成轴对齐 AABB（只收 6 面全轴对齐的刷子）"""
    out = []
    for m in re.finditer(r'(?m)^[ \t]*solid[ \t]*\r?$', txt):
        s = txt.index("{", m.end())
        d, i = 0, s
        while i < len(txt):
            c = txt[i]
            if c == "{":
                d += 1
            elif c == "}":
                d -= 1
                if d == 0:
                    break
            i += 1
        blk = txt[s:i + 1]
        vals = [set(), set(), set()]
        ok = True
        npl = 0
        for sm in re.finditer(r'"plane"\s+"\s*\(([^)]+)\)\s*\(([^)]+)\)\s*\(([^)]+)\)', blk):
            tri = [[float(x) for x in g.split()] for g in sm.groups()]
            n = np.cross(np.array(tri[1]) - np.array(tri[0]), np.array(tri[2]) - np.array(tri[0]))
            ln = np.linalg.norm(n)
            npl += 1
            if ln < 1e-9:
                ok = False
                break
            n = n / ln
            a = int(np.argmax(np.abs(n)))
            if abs(abs(n[a]) - 1.0) > 1e-4:       # 非轴对齐面 → 这个刷子不参与演示
                ok = False
                break
            vals[a].add(round(float(tri[0][a]), 4))
        # 每个轴必须恰好两个不同坐标（VMF 的法线朝向不可靠，直接取 min/max 更稳）
        if ok and npl == 6 and all(len(v) == 2 for v in vals):
            lo = [min(v) for v in vals]
            hi = [max(v) for v in vals]
            if all(hi[k] - lo[k] > 1e-6 for k in range(3)):
                # 输出必须是**按轴交错**的 [xmin,xmax,ymin,ymax,zmin,zmax]，与 bbox_of_sides 同布局
                out.append([lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]])
    return np.array(out, dtype=float)


def ray_hit(B, P, D):
    """滑块法：返回沿 D 的最近正向命中距离（无命中 → inf）

    注意：B 的列序是 [xmin,xmax,ymin,ymax,zmin,zmax]（按轴交错），
    必须拆成 lo=B[:,0::2] / hi=B[:,1::2]，不能切 [:,0:3] / [:,3:6]。
    """
    lo, hi = B[:, 0::2], B[:, 1::2]
    with np.errstate(divide="ignore", invalid="ignore"):
        inv = 1.0 / np.where(np.abs(D) < 1e-12, 1e-12, D)
        t0 = (lo - P) * inv
        t1 = (hi - P) * inv
        tmin = np.minimum(t0, t1).max(axis=1)
        tmax = np.maximum(t0, t1).min(axis=1)
    ok = (tmax >= np.maximum(tmin, 0.0)) & (tmin > 1e-6)
    if not ok.any():
        return float("inf")
    return float(tmin[ok].min())


def main():
    txt = open(VMF, "rb").read().decode("latin-1")
    B = boxes_from_vmf(txt)
    sc = json.load(open(SIDE, encoding="utf-8"))
    ops = sc["openings"]
    print("刷子(轴对齐可测) %d 个 / 开口 %d 处" % (len(B), len(ops)))

    bad = []
    stats = {"out": [], "up": [], "down": [], "side": []}
    for o in ops:
        cx, cy, cz = o["center"]
        ax, sgn, inset = o["axis"], o["outward"], o["inset"]
        w, h = o["w"], o["h"]
        # 1) 外法向：洞口中心（在墙厚中点）往外 30u 处朝洞里打，第一击应落在玻璃前表面
        # 墙面在中心外侧 th/2 处，玻璃面又内退 inset → 期望命中 30 + (inset − th/2)
        n = np.array([1.0, 0, 0]) if ax == "x" else np.array([0, 1.0, 0])
        n = n * sgn
        P = np.array([cx, cy, cz], dtype=float) + n * 30.0
        d = ray_hit(B, P, -n)
        exp_out = 30.0 + (inset - o["wall_thickness"] / 2.0)
        stats["out"].append(d)
        if abs(d - exp_out) > TOL:
            bad.append((o["index"], "外法向", round(d, 3), round(exp_out, 3)))
        # 2) 上 / 下 / 侧
        for tag, D, exp in (("up", np.array([0, 0, 1.0]), h / 2.0),
                            ("down", np.array([0, 0, -1.0]), h / 2.0)):
            d2 = ray_hit(B, np.array([cx, cy, cz], dtype=float), D)
            stats[tag].append(d2)
            if abs(d2 - exp) > TOL:
                bad.append((o["index"], tag, round(d2, 3), round(exp, 3)))
        lat = np.array([0, 1.0, 0]) if ax == "x" else np.array([1.0, 0, 0])
        d3 = min(ray_hit(B, np.array([cx, cy, cz], dtype=float), lat),
                 ray_hit(B, np.array([cx, cy, cz], dtype=float), -lat))
        stats["side"].append(d3)
        if abs(d3 - w / 2.0) > TOL:
            bad.append((o["index"], "侧向", round(d3, 3), round(w / 2.0, 3)))

    print("\n=== 四向射线实测（全量 %d 处 × 4 条） ===" % len(ops))
    for k in ("out", "up", "down", "side"):
        a = np.array(stats[k])
        print("  %-5s 命中距离 min %.3f / 中位 %.3f / max %.3f  非 inf 数 %d"
              % (k, a.min(), np.median(a), a.max(), int(np.isfinite(a).sum())))
    print("  不符（>%.2fu）%d 条" % (TOL, len(bad)))
    for b in bad[:12]:
        print("    ", b)

    ok = not bad
    print("\n结论：%s" % ("PASS —— 每处开口都是真有厚度的凹洞（玻璃面=内退 inset、上下命中窗台/窗楣、左右命中窗框）"
                        if ok else "FAIL —— 存在与设计不符的开口"))
    json.dump({"boxes": len(B), "openings": len(ops), "bad": bad[:50],
               "med": {k: float(np.median(np.array(v))) for k, v in stats.items()},
               "pass": ok},
              open(os.path.join(os.path.dirname(SIDE), "_facade_raycheck.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
