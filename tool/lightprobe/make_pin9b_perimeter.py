# -*- coding: utf-8 -*-
"""R554 备选变体 pin9b：按"全图足迹 700u 网格"补外围灯（针对内城之外的黑帧区）。

为什么另出一个变体而不是改 pin9：
  R554 给的工序是"沿道路骨架 500u 布灯"。我把 21 盏算出来之后核查了一遍：
  它们全部落在 5 个内城街区（-4477..-1653 / x 335..1016 / x 3490..4379 几片），
  而 7 个实测黑帧机位里有 6 个离最近新灯 600–2400u（只有 (3850,-2312.5) 拿到 123u 的一盏）。
  也就是说：路网布灯对这一批黑帧无效（那些位置本就不是我识别出来的"道路薄板"）。
  所以 pin9 保持 R554 原样交付，这里另出 pin9b 作为"外围补光"的对照件，由主代理拍板。

规则（生成器级，不是逐点手补）：
  1. 取全图足迹 bbox，按 700u 网格铺点
  2. 每点 z 取"最近既有灯的 z"（借用街道标高），夹到 [200,700]
  3. 去重：与任何既有灯 <400u 直接丢
  4. 上限 60 盏；超了网格放宽到 900u 重排
  5. 灯参数：_light 255 245 225 90 / _distance 600（reach 比 500u 间距大，保证覆盖面重叠）
"""
import math
import os
import re

# 复用 pin9 脚本里的解析器，避免第二套实现
import importlib.util
spec = importlib.util.spec_from_file_location("m9", r"D:\L4D2_Work\repo\tool\lightprobe\make_pin9_lightcoverage.py")
m9 = importlib.util.module_from_spec(spec)
import sys
sys.argv = ["x"]
spec.loader.exec_module(m9)

SRC = m9.DST  # pin9 作为基座
OUT_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin9b"
OUT = os.path.join(OUT_DIR, "golden_medium_wall_pin9b.vmf")

NEW_LIGHT = ('\t\t"classname" "light"\n'
             '\t\t"origin" "%g %g %g"\n'      # 注意：模板里带三个占位，写入时必须 % 代入
             '\t\t"_light" "255 245 225 90"\n'
             '\t\t"_distance" "600"\n'
             '\t\t"_lightHDR" "-1 -1 -1 1"\n'
             '\t\t"spawnflags" "0"\n')

txt = open(SRC, "rb").read().decode("utf-8", "replace")
raw = txt.encode("utf-8")              # 解析器吃 bytes，这里显式转换（与 pin9 脚本同口径）
solids = m9.parse_solids(raw)          # [{'bbox':(x0,y0,z0,x1,y1,z1), 'upmats':[...]}]
lights = m9.parse_lights(raw)          # [(x,y,z)]

xs, ys = [], []
for s in solids:                       # bbox 是 (x0,y0,z0,x1,y1,z1)
    b = s["bbox"]
    xs += [b[0], b[3]]
    ys += [b[1], b[4]]
print("足迹 x[%.0f,%.0f] y[%.0f,%.0f] solids=%d lights=%d" % (min(xs), max(xs), min(ys), max(ys), len(solids), len(lights)))

def build(step, dedup=400.0, cap=60):
    cands = []
    x = min(xs) + step / 2
    while x < max(xs):
        y = min(ys) + step / 2
        while y < max(ys):
            # z 借用最近既有灯的标高（街道标高），夹紧防止跑到天上或地下
            d, near = min(((math.hypot(x - l[0], y - l[1]), l) for l in lights), key=lambda t: t[0])
            z = min(max(near[2], 200.0), 700.0)
            cands.append((round(x, 2), round(y, 2), round(z, 2), d))
            y += step
        x += step
    keep = []
    for (x, y, z, d) in cands:
        p = (x, y, z)
        if any(math.dist(p, q) < dedup for q in lights):
            continue
        if any(math.dist(p, q) < dedup for q in keep):
            continue
        keep.append(p)
    return keep, len(cands)

keep, ncand, step_used = [], 0, 0
for step in (700.0, 900.0, 1100.0, 1300.0):   # 逐级放宽，直到落进 60 盏上限
    keep, ncand = build(step)
    step_used = step
    if len(keep) <= 60:
        break
print("候选 %d，去重后 %d 盏（网格 %g）" % (ncand, len(keep), step_used))

# 不能超过 pin9 的实体上限（60 盏），超了直接报错而不是静默截断
assert len(keep) <= 60, "超过 60 盏上限，需放宽网格"
assert len(keep) > 0, "一盏都没放下，网格太稀"

# 把新灯插到最后一个实体之后（VMF 尾部），保持文本其余部分逐字节不变
anchor = txt.rstrip().rstrip("}").rstrip()
# 每个灯单独代三个坐标（上一版漏了 % 代入，写出的是字面 "%g %g %g"，已被回读脚本抓住）
add = "".join("entity\n{\n" + (NEW_LIGHT % p) + "}\n" for p in keep)
out = txt[:len(anchor)] + "\n" + add + "}\n"
os.makedirs(OUT_DIR, exist_ok=True)
open(OUT, "w", encoding="utf-8", newline="\n").write(out)
print("已写", OUT, os.path.getsize(OUT), "B")
print("新灯:", keep)