# -*- coding: utf-8 -*-
"""R562 复核：pin35 相对 pin34 到底改了哪些行（逐行比对，越界即报）"""
import re, sys, hashlib
A = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin34\golden_medium_wall_pin34.vmf"
B = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin35\golden_medium_wall_pin35.vmf"
a = open(A, "rb").read().decode("latin-1").split("\n")
b = open(B, "rb").read().decode("latin-1").split("\n")
print("行数 pin34=%d pin35=%d" % (len(a), len(b)))
assert len(a) == len(b)
diff = [i for i in range(len(a)) if a[i] != b[i]]
print("不同行数 = %d" % len(diff))
kinds = {"mat_glass": 0, "mat_roof": 0, "axis": 0, "other": []}
for i in diff:
    x, y = a[i], b[i]
    if "window_glass_lit2" in y and "window_glass_lit" in x:
        kinds["mat_glass"] += 1
    elif "roof_shingle" in y and '"material" "coord2map/roof"' in x:
        kinds["mat_roof"] += 1
    elif "axis" in x and "0.375" in y and "0.8" in x:
        kinds["axis"] += 1
    else:
        kinds["other"].append((i + 1, x.strip()[:60], y.strip()[:60]))
print("  玻璃材质名: %d" % kinds["mat_glass"])
print("  屋面材质名: %d" % kinds["mat_roof"])
print("  屋面 UV scale: %d" % kinds["axis"])
print("  意外改动: %d" % len(kinds["other"]))
for t in kinds["other"][:10]:
    print("    行%d  %s  →  %s" % t)
for p in (A, B):
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    print("%s\n  %d B  sha256=%s" % (p, len(open(p,'rb').read()), h))
