# -*- coding: utf-8 -*-
"""brush 面多边形提取：给出每张面的真实多边形（面积/质心/底边/法线/材质）。

R555 要"面积 ≥20000、沿面长每 600u 取点、高度取该面底边+180"，这些量必须来自真实面多边形，
不能像上一层那样用 bbox 或"3 个共面点"近似。

两处曾踩的坑（写在代码里防止再踩）：
 1. 判 solid 行不能用 r'^\\s*solid\\s*$' —— \\s* 会把换行吃掉，导致 0 命中；要写 [ \\t]*\\r?$
 2. 平面朝向不能用"所有面点均值当内部点"来确定 —— 近平行面的交点会飞到天边，均值被污染，
    连带面积算出 1e13 这种荒谬值。改成：用**其它面的原始三点**（凸体的边界面点必然在内部侧）
    投票定朝向，robust 且不需要内部点。
"""
import re

import numpy as np


def parse_faces(path):
    """返回 list of brush: dict(planes=(k,4), offsets=[k], faces=[dict])"""
    buf = open(path, "rb").read()
    out = []
    for m in re.finditer(rb'(?m)^[ \t]*solid[ \t]*\r?$', buf):
        s = buf.index(b"{", m.end())
        d, i = 0, s
        while i < len(buf):
            if buf[i:i + 1] == b"{":
                d += 1
            elif buf[i:i + 1] == b"}":
                d -= 1
                if d == 0:
                    break
            i += 1
        blk = buf[s:i + 1]

        sides = []
        for sm in re.finditer(rb'side\s*\{(.*?)\n\t\}', blk, re.S):
            sb = sm.group(1)
            pm = re.search(rb'"plane"\s+"\s*\(([^)]+)\)\s*\(([^)]+)\)\s*\(([^)]+)\)', sb)
            mm = re.search(rb'"material"\s+"([^"]+)"', sb)
            if not pm:
                continue
            p = [np.array([float(x) for x in g.split()]) for g in pm.groups()]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            ln = np.linalg.norm(n)
            if ln < 1e-9:
                continue
            n = n / ln
            sides.append({"n": n, "d": float(np.dot(n, p[0])),
                          "tri": p, "mat": mm.group(1).decode() if mm else ""})
        if len(sides) < 4:
            continue

        # --- 朝向：先用"所有 side 原始三点的均值"作内部点 c ---
        # 曾用"其它面点投票"，但在楔形 brush 上失败：多个面的三点全压在目标面上，median 恰为 0，
        # 判不出朝向，最终 5 个面全部求不出多边形（brush0 实测 faces=0）。
        # 改用内部点：对每个平面，若 n·c - d > 0 说明法线朝内，翻一次，保证全部 n·x ≤ d。
        allpts = np.array([q for sj in sides for q in sj["tri"]])
        c = allpts.mean(axis=0)
        flipped = []
        for k, sk in enumerate(sides):
            f = -1.0 if float(sk["n"] @ c - sk["d"]) > 0 else 1.0
            flipped.append((sk["n"] * f, sk["d"] * f, sk["mat"]))
        faces = []
        for k in range(len(flipped)):
            P = np.array([[*(flipped[k][0]), flipped[k][1]]] +
                         [[*(flipped[j][0]), flipped[j][1]] for j in range(len(flipped)) if j != k])
            n, dd, mat = flipped[k]
            pts = _polygon(P, 0)
            if pts is None:
                continue
            a = 0.0
            cen = pts.mean(axis=0)
            for t in range(1, len(pts) - 1):
                a += 0.5 * np.linalg.norm(np.cross(pts[t] - pts[0], pts[t + 1] - pts[0]))
            faces.append({"pts": pts, "n": n, "d": dd, "area": float(a),
                          "centroid": cen, "zmin": float(pts[:, 2].min()),
                          "zmax": float(pts[:, 2].max()), "mat": mat})
        out.append({"sides": len(sides), "faces": faces})
    return out


def _polygon(P, k, eps=0.5):
    """第 k 面的凸多边形顶点（平面内极角排序）。eps 用 0.5：VMF 坐标只保 2 位小数。"""
    n = P[k, :3]
    cand = []
    idx = [j for j in range(len(P)) if j != k]
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            A = np.array([n, P[idx[a], :3], P[idx[b], :3]])
            det = np.linalg.det(A)
            if abs(det) < 1e-4:                     # 近平行：解出来的点会飞，直接丢
                continue
            x = np.linalg.solve(A, np.array([P[k, 3], P[idx[a], 3], P[idx[b], 3]]))
            if not np.all(np.isfinite(x)):
                continue
            if np.max(np.abs(x)) > 1e6:             # 病态解直接丢（地图量级 <1e4）
                continue
            if np.all(P[:, :3] @ x - P[:, 3] <= eps):
                cand.append(x)
    if len(cand) < 3:
        return None
    C = np.array(cand)
    keep = []
    for p in C:
        if not any(np.linalg.norm(p - q) < 0.5 for q in keep):
            keep.append(p)
    if len(keep) < 3:
        return None
    K = np.array(keep)
    cen = K.mean(axis=0)
    t = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(n, t)
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    ang = np.arctan2((K - cen) @ v, (K - cen) @ u)
    return K[np.argsort(ang)]