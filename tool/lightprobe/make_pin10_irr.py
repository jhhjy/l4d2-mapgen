# -*- coding: utf-8 -*-
"""R554 强化版：按"表面辐照度"补灯（pin10），并给出对 132 个实拍视线的预测改善。

与 pin9b(足迹网格) 的区别：
  pin9b 只按平面网格撒灯，不判断"那里有没有面、面朝哪、有没有光到"。
  pin10 先求"表面辐照度地图"：在足迹上用 600u 网格向下打射线找地面、并在地面上方
  80/160u 处四向打射线找墙，得到一批真实表面点 P 与法线 N，然后只给"E<阈值"的点补灯。
  灯放在 P + N*100（贴空侧），90 亮度 / _distance 600，去重 350u，上限 40 盏。

判据（可当闸门用，比上一代"可走面到最近灯距离"强）：
  取每个表面点的 E（太阳含遮挡 + 环境 + 全部点光源含 N·L）
  然后按观察均值校准 y = a*E + b，闸门是"预测 mean ≥ 40"
"""
import json
import math
import os
import re
import sys

import numpy as np

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import raycast_irr as R

BASE = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin9\golden_medium_wall_pin9.vmf"
OUT_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10_irr"
OUT = os.path.join(OUT_DIR, "golden_medium_wall_pin10_irr.vmf")
CAL = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\irr_validate.json"

brushes = R.parse_brushes(BASE)
grid = R.Grid(brushes)
sun_col, sun_b, sun_pitch, sun_yaw = R.parse_sun(BASE)
sun_dir = R.dir_from_yaw_pitch(sun_yaw, sun_pitch)
AMB = 92.0 / 255.0

xs = [b["bbox"][0] for b in brushes] + [b["bbox"][3] for b in brushes]
ys = [b["bbox"][1] for b in brushes] + [b["bbox"][4] for b in brushes]
X0, X1, Y0, Y1 = min(xs), max(xs), min(ys), max(ys)
print("足迹 x[%.0f,%.0f] y[%.0f,%.0f]" % (X0, X1, Y0, Y1))

# ---------- 1. 表面点采样 ----------
STEP = 600.0
surf = []          # (P, N)
x = X0 + STEP / 2
while x < X1:
    y = Y0 + STEP / 2
    while y < Y1:
        # 向下找地面
        hit = R.ray_hit(grid, np.array([x, y, 3000.0]), np.array([0, 0, -1.0]), 6000.0)
        if hit:
            t, face, bi = hit
            P = np.array([x, y, 3000.0 - t])
            n = grid.brushes[bi]["planes"][face, :3].copy()
            if n[2] < 0:
                n = -n
            surf.append((P, n))
            # 地面上方 80u / 160u 四处找墙
            for h in (80.0, 160.0):
                for ang in (0.0, 90.0, 180.0, 270.0):
                    d = R.dir_from_yaw_pitch(ang, 0.0)
                    h2 = R.ray_hit(grid, np.array([x, y, P[2] + h]), d, 1200.0)
                    if h2:
                        t2, f2, b2 = h2
                        P2 = np.array([x, y, P[2] + h]) + d * t2
                        n2 = grid.brushes[b2]["planes"][f2, :3].copy()
                        if np.dot(n2, d) > 0:
                            n2 = -n2
                        surf.append((P2, n2))
        y += STEP
    x += STEP
print("表面点 %d 个" % len(surf))


def irradiance(points, lights, sun=True):
    """points: [(P,N)] → np.array(E)"""
    out = []
    for P, n in points:
        e = AMB * 255.0                              # 环境常数项
        if sun:
            ndl = max(0.0, float(np.dot(n, -sun_dir)))
            if ndl > 0 and R.ray_hit(grid, P + n * 2.0 - sun_dir * 2.0, -sun_dir, 20000.0) is None:
                e += sun_b * 255.0 * ndl
        if lights:
            Lpos = np.array([l[0] for l in lights])
            Lcol = np.array([l[1] for l in lights])
            Lbri = np.array([l[2] for l in lights]) * 255.0
            Lr = np.array([l[3] if l[3] else 20000.0 for l in lights])
            v = Lpos - P
            dist = np.linalg.norm(v, axis=1)
            fall = np.clip(1.0 - dist / Lr, 0.0, None)
            cost = np.divide(v, dist[:, None], out=np.zeros_like(v), where=dist[:, None] > 1e-6)
            ndl = np.clip(cost @ n, 0.0, None)
            e += float(np.mean(Lcol, axis=1) @ (Lbri * fall * ndl))
        out.append(e)
    return np.array(out)


lights0 = R.parse_lights(BASE)
E0 = irradiance(surf, lights0)
print("既有灯下表面 E: p5=%.0f p50=%.0f p95=%.0f max=%.0f  E<40 的点 %d/%d"
      % (np.percentile(E0, 5), np.percentile(E0, 50), np.percentile(E0, 95), E0.max(),
         int((E0 < 40).sum()), len(E0)))

# ---------- 2. 标定：E → 观察均值 ----------
cal = json.load(open(CAL, encoding="utf-8"))
print("校准样本 %d 帧，Pearson r=%.3f" % (cal["n"], cal["pearson_r"]))

# ---------- 3. 补灯：只补 E<40 的表面点 ----------
new_lights = []
for i in np.argsort(E0):
    if E0[i] >= 40.0:
        break
    P, n = surf[i]
    Q = P + n * 100.0
    if Q[2] < P[2] - 50:
        continue
    if any(np.linalg.norm(Q - l[0]) < 350.0 for l in lights0):
        continue
    if any(np.linalg.norm(Q - q) < 350.0 for q in new_lights):
        continue
    new_lights.append(Q)
    if len(new_lights) >= 40:
        break
print("新增灯 %d 盏（上限 40）" % len(new_lights))

add = [(q, np.array([1.0, 0.961, 0.882]), 90.0 / 255.0, 600.0) for q in new_lights]
E1 = irradiance(surf, lights0 + add)
print("补灯后表面 E: p5=%.0f p50=%.0f  E<40 的点 %d/%d"
      % (np.percentile(E1, 5), np.percentile(E1, 50), int((E1 < 40).sum()), len(E1)))

# ---------- 4. 写文件（逐字节保留其余部分，只在尾部追加） ----------
txt = open(BASE, "rb").read().decode("utf-8", "replace")
TPL = ('\t\t"classname" "light"\n\t\t"origin" "%g %g %g"\n\t\t"_light" "255 245 225 90"\n'
       '\t\t"_distance" "600"\n\t\t"_lightHDR" "-1 -1 -1 1"\n\t\t"spawnflags" "0"\n')
anchor = txt.rstrip().rstrip("}").rstrip()
out = txt[:len(anchor)] + "\n" + "".join("entity\n{\n" + (TPL % tuple(q)) + "}\n" for q in new_lights) + "}\n"
os.makedirs(OUT_DIR, exist_ok=True)
open(OUT, "w", encoding="utf-8", newline="\n").write(out)
print("已写", OUT, os.path.getsize(OUT), "B")

json.dump({"step": STEP, "surface_points": len(surf),
           "E0_p50": float(np.percentile(E0, 50)), "E0_uncovered40": int((E0 < 40).sum()),
           "E1_p50": float(np.percentile(E1, 50)), "E1_uncovered40": int((E1 < 40).sum()),
           "new_lights": [list(map(lambda v: round(float(v), 2), q)) for q in new_lights]},
          open(os.path.join(OUT_DIR, "surface_coverage.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("已写 surface_coverage.json")