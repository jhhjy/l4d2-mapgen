# -*- coding: utf-8 -*-
"""核查 7 个黑帧机位是否落在 displacement 地形上（dispinfo 不属 brush，我的道路薄板识别看不到它）。"""
import re, math
DST = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin9\golden_medium_wall_pin9.vmf"
t = open(DST, 'rb').read().decode('utf-8','replace')
print("dispinfo 出现次数:", t.count('dispinfo'))
# dispinfo 块里的 startposition
starts = [tuple(float(x) for x in m.group(1).split()[:3])
          for m in re.finditer(r'"startposition"\s+"([^"]+)"', t)]
print("带 startposition 的 dispinfo:", len(starts))
if starts:
    xs=[p[0] for p in starts]; ys=[p[1] for p in starts]; zs=[p[2] for p in starts]
    print("disp bbox x[%.0f,%.0f] y[%.0f,%.0f] z[%.0f,%.0f]" % (min(xs),max(xs),min(ys),max(ys),min(zs),max(zs)))
dark=[(1812.5,75.0,502.0),(-2950.0,875.0,334.0),(3050.0,1150.0,484.0),
      (3450.0,0.0,471.8),(2787.5,-2175.0,439.0),(3850.0,-2312.5,438.0),
      (2000.0,-4587.5,430.0)]
print("\n黑帧机位 → 最近 dispinfo 起点（XY 平面距离）:")
for c in dark:
    d=min((math.hypot(c[0]-p[0],c[1]-p[1]),p) for p in starts) if starts else (None,None)
    print("   cam%-28s 最近 disp 起点 %.1f u  %s" % (c, d[0], d[1]))
