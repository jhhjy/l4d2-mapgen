#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R537：白盒子立面实拍取数（白墙的面积占比、灰度、以及"有没有纹理"的平坦度判据）

为什么这么测：
  - 灰度：直接给用户要的实测数（白墙区域 mean / p50 / p90）。
  - 平坦度：如果一块立面 σ 很小、且几乎没有局部梯度，说明它是**无纹理面**
    （材质缺失回落 / 或 UV 拉伸到看不见图案）；若 σ 有量级但整体接近 250，
    那是**纹理在、被光打爆**。这条能把"缺材质"和"过曝"分开。
  - 过曝占比：p_any250 直接对上 gate 的 shot.overexposed 判据。
"""
import json
import os
import sys

import numpy as np
from PIL import Image

SHOTS = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots"
# D1/D2 一带最集中的白盒子：取几张前/左向
PICKS = [
    ("n1", "D1"),
    ("n1", "D2"),
    ("n2", "D1"),
    ("n2", "D2"),
]


def gray(im):
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    return 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]


def region_stats(g, mask):
    v = g[mask]
    if v.size == 0:
        return None
    gx = np.abs(np.diff(g, axis=1))[:, :-1]
    return {
        "n": int(v.size),
        "mean": float(v.mean()),
        "p50": float(np.percentile(v, 50)),
        "p90": float(np.percentile(v, 90)),
        "std": float(v.std()),
    }


def main():
    print(f"{'批次':<5}{'点':<5}{'方向':<4}{'白墙像素':>9}{'mean':>8}{'p50':>8}{'p90':>8}{'σ':>7}{'≥250占比':>9}")
    agg = []
    for batch, tag in PICKS:
        d = os.path.join(SHOTS, batch)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".png") or tag + "_" not in fn:
                continue
            if not any(x in fn for x in ("前", "左", "右", "后")):
                continue
            g = gray(Image.open(os.path.join(d, fn)))
            # 白墙判定：高亮 + 低饱和（近灰）——白盒子立面在实拍里就是"亮而几乎无色"
            a = np.asarray(Image.open(os.path.join(d, fn)).convert("RGB")).astype(np.float32)
            mx = a.max(axis=2); mn = a.min(axis=2)
            sat = np.where(mx > 1e-3, (mx - mn) / np.maximum(mx, 1e-3), 0)
            mask = (g > 170) & (sat < 0.12)
            st = region_stats(g, mask)
            if not st or st["n"] < 3000:
                continue
            share250 = float((g[mask] >= 250).mean())
            print(f"{batch:<5}{tag:<5}{os.path.basename(fn).split('_')[-1][:3]:<4}"
                  f"{st['n']:>9}{st['mean']:>8.1f}{st['p50']:>8.1f}{st['p90']:>8.1f}{st['std']:>7.1f}{share250*100:>8.1f}%")
            agg.append(st)
    if agg:
        print(f"\n合计 {len(agg)} 张：白墙像素 mean={np.mean([a['mean'] for a in agg]):.1f}"
              f"  σ中位={np.median([a['std'] for a in agg]):.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())