# -*- coding: utf-8 -*-
"""R562：诊断现有贴图的方向性（找"竹席"斜纹的真凶）"""
import sys
import numpy as np
from _vtf import vtf_load

def report(name, rgb):
    lum = 0.2126*rgb[:,:,0] + 0.7152*rgb[:,:,1] + 0.0722*rgb[:,:,2]
    h, w = lum.shape
    print("\n== %s ==" % name)
    print("  luma mean=%.1f std=%.1f min=%.0f max=%.0f" % (lum.mean(), lum.std(), lum.min(), lum.max()))
    for axis, label in ((0, "纵向(行均值剖面)"), (1, "横向(列均值剖面)")):
        prof = lum.mean(axis=axis)
        f = np.abs(np.fft.rfft(prof - prof.mean()))
        k = int(np.argmax(f[1:]) + 1)
        dc = abs(np.fft.rfft(prof)[0]) + 1e-9
        print("  %s 主周期 %d: %.1f px（振幅占直流 %.0f%%）" % (label, k, len(prof)/k, 100*f[k]/dc))
    gy, gx = np.gradient(lum)
    mag = np.hypot(gx, gy)
    ang = (np.degrees(np.arctan2(gy, gx)) + 180) % 180
    sel = mag > np.percentile(mag, 88)
    hist, edges = np.histogram(ang[sel], bins=12, range=(0, 180))
    print("  强梯度方向直方图（0=水平边，90=竖直边，45/135=斜纹）：")
    for i in range(12):
        print("     %3d-%3d°  %6d  %s" % (edges[i], edges[i+1], hist[i], "#"*int(40*hist[i]/max(1,hist.max()))))
    print("  主方向 %d°  峰值/均值 = %.2f" % (edges[int(np.argmax(hist))], hist.max()/max(1.0, hist.mean())))

for p in sys.argv[1:]:
    rgb, w, h, mips, fmt = vtf_load(p)
    report(p.split("\\")[-1] + " (fmt=%d %dx%d mips=%d)" % (fmt, w, h, mips), rgb)
