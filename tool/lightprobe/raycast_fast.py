# -*- coding: utf-8 -*-
"""快速射线求交（批量版 v2）：给 216 机位 × 1296 射线用。

v1 的问题：候选收集用"沿射线按 0.5 格长抽样 + 取 5 邻格"，一条射线要查 ~390 次格子，
且 ids 列表重复，实测 4.29 ms/条（和慢版一样慢）。
v2 改为标准 2D DDA：只走射线真正穿过的格子，格子数 ≈ 走过的格数，并且对 ids 去重。

正确性仍与慢版逐条比对（一致才算数）。
"""
import math

import numpy as np

PAD_D = 1e12


def load(path):
    """返回 (BR, cells, cell, bbox, brushes)"""
    from brush_faces import parse_faces
    brushes = parse_faces(path)
    allpl = [np.array([[*(f["n"]), f["d"]] for f in b["faces"]]) for b in brushes]
    kmax = max(len(p) for p in allpl)
    BR = np.zeros((len(allpl), kmax, 4))
    BR[:, :, 3] = PAD_D
    bbox = np.zeros((len(allpl), 6))
    for i, p in enumerate(allpl):
        BR[i, :len(p)] = p
        pts = np.vstack([f["pts"] for f in brushes[i]["faces"]])
        bbox[i] = [pts[:, 0].min(), pts[:, 1].min(), pts[:, 2].min(),
                   pts[:, 0].max(), pts[:, 1].max(), pts[:, 2].max()]
    cell = 512.0
    cells = {}
    for i in range(len(allpl)):
        x0, y0, _, x1, y1, _ = bbox[i]
        for cx in range(int(math.floor(x0 / cell)), int(math.floor(x1 / cell)) + 1):
            for cy in range(int(math.floor(y0 / cell)), int(math.floor(y1 / cell)) + 1):
                cells.setdefault((cx, cy), []).append(i)
    return BR, cells, cell, bbox, brushes


def _cells_along(o, d, cell, tmax):
    """标准 2D DDA：返回射线穿过的格子 (cx, cy) 列表（含起终点格）"""
    cx = int(math.floor(o[0] / cell))
    cy = int(math.floor(o[1] / cell))
    # 步进方向与首个边界距离
    if d[0] > 1e-12:
        stepx, tmaxx = 1, ((cx + 1) * cell - o[0]) / d[0]
        dx = cell / d[0]
    elif d[0] < -1e-12:
        stepx, tmaxx = -1, (cx * cell - o[0]) / d[0]
        dx = -cell / d[0]
    else:
        stepx, tmaxx, dx = 0, 1e18, 1e18
    if d[1] > 1e-12:
        stepy, tmaxy = 1, ((cy + 1) * cell - o[1]) / d[1]
        dy = cell / d[1]
    elif d[1] < -1e-12:
        stepy, tmaxy = -1, (cy * cell - o[1]) / d[1]
        dy = -cell / d[1]
    else:
        stepy, tmaxy, dy = 0, 1e18, 1e18
    out = [(cx, cy)]
    t = 0.0
    while t <= tmax:
        if tmaxx < tmaxy:
            t = tmaxx
            cx += stepx
            tmaxx += dx
        else:
            t = tmaxy
            cy += stepy
            tmaxy += dy
        if t > tmax:
            break
        out.append((cx, cy))
        if len(out) > 3000:
            break
    return out


def cast(BR, cells, cell, o, d, tmax=20000.0):
    """单条射线 → (t, brush_id, face_idx) 或 None"""
    o = np.asarray(o, float)
    d = np.asarray(d, float)
    ids = set()
    for key in _cells_along(o, d, cell, tmax):
        got = cells.get(key)
        if got:
            ids.update(got)
    if not ids:
        return None
    arr = np.fromiter(ids, dtype=np.int32, count=len(ids))
    sub = BR[arr]
    nd = sub[:, :, :3] @ d
    no = sub[:, :, :3] @ o - sub[:, :, 3]
    par = np.abs(nd) < 1e-9
    miss = (par & (no > 1e-6)).any(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        tt = -no / nd
    tn = np.where((nd < 0) & ~par, tt, -np.inf)
    tf = np.where((nd > 0) & ~par, tt, np.inf)
    TN = tn.max(axis=1)
    TF = tf.min(axis=1)
    ok = (~miss) & (TN <= TF) & (TN > 1e-3) & (TN < tmax)
    if not ok.any():
        return None
    idx = np.where(ok)[0]
    best = idx[np.argmin(TN[idx])]
    return float(TN[best]), int(arr[best]), int(np.argmax(tn[best]))