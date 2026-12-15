#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R537：直接复用 _r537_whitebox.py 的解析结果（它已能正确切 func_detail 与竖直面），
只做一层统计：按 (x,y) 归并上下叠块 → 数出"纯 cinderwall02 楼栋"。

不重复造解析器：那套正则已在 _r537_whitebox.py 里验证过能跑通 1329 个实体块。
"""
import collections
import re
import subprocess
import sys

OUT = subprocess.run([sys.executable, r"D:\L4D2_Work\_r526\pending\_r537_whitebox.py"],
                     capture_output=True, text=True, encoding="utf-8", errors="replace").stdout

pat = re.compile(r"#(\d+)\s+中心\(\s*(-?\d+),\s*(-?\d+)\)\s+顶 z=\s*(-?\d+)\s+竖直面\s+(\d+)\s+(.*)")
bld = collections.defaultdict(list)
for line in OUT.splitlines():
    m = pat.search(line)
    if not m:
        continue
    x, y, z, n, mats = int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5)), m.group(6)
    hist = collections.Counter()
    for name, cnt in re.findall(r"([\w/]+) ×?(\d+)", mats.replace("×", " ")):
        pass
    for name, cnt in re.findall(r"([A-Za-z0-9_/]+)\s*[×x]\s*(\d+)", mats):
        hist[name] += int(cnt)
    bld[(x, y)].append((z, n, hist))

pure, mixed = [], []
for k, vs in bld.items():
    tot = collections.Counter()
    for z, n, h in vs:
        tot.update(h)
    share = tot["concrete/cinderwall02"] / max(1, sum(tot.values()))
    (pure if share >= 0.999 else mixed).append((k, max(z for z, _, _ in vs), sum(tot.values()), dict(tot)))

print(f"楼栋（按 XY 归并上下叠块）总数 {len(bld)}；纯 cinderwall02 {len(pure)}；混排 {len(mixed)}")
print("\n纯白盒楼栋：顶z / 中心 / 竖直面数")
for k, z, n, tot in sorted(pure, key=lambda r: -r[1]):
    print(f"  z={z:6d}  ({k[0]:7d},{k[1]:7d})  面={n:3d}  材质={tot}")
print("\n混排楼栋：")
for k, z, n, tot in sorted(mixed, key=lambda r: -r[1]):
    print(f"  z={z:6d}  ({k[0]:7d},{k[1]:7d})  面={n:3d}  {tot}")