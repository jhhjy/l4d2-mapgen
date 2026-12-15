# -*- coding: utf-8 -*-
"""R550 补充普查：现有 `_distance` 取值分布，以及 13 个缺 `_lightHDR` 的实体是什么。"""
import re
import sys
from collections import Counter

VMF = sys.argv[1] if len(sys.argv) > 1 else r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin4b\golden_medium_wall_pin4b.vmf"
buf = open(VMF, "rb").read()


def match_brace(b, s):
    lvl, i = 0, s
    while i < len(b):
        c = b[i:i + 1]
        if c == b"{":
            lvl += 1
        elif c == b"}":
            lvl -= 1
            if lvl == 0:
                return i
        i += 1


ents = []
for m in re.finditer(rb'(?m)^entity\s*\r?\n[ \t]*\{', buf):
    lb = buf.index(b"{", m.start())
    rb = match_brace(buf, lb)
    cm = re.search(rb'"classname"\s+"([^"]*)"', buf[lb:rb])
    ents.append((cm.group(1).decode() if cm else "?", lb, rb))

d_light = Counter()
d_spot = Counter()
no_hdr = []
for cls, lb, rb in ents:
    if cls not in ("light", "light_spot"):
        continue
    body = buf[lb:rb].decode("utf-8", "surrogateescape")
    kmap = dict(re.findall(r'"([^"]*)"\s+"([^"]*)"', body))
    dv = kmap.get("_distance", "(缺失)")
    (d_light if cls == "light" else d_spot)[dv] += 1
    if "_lightHDR" not in kmap:
        no_hdr.append((cls, kmap.get("_light", ""), kmap.get("_distance", "(缺失)"), kmap.get("style", "-")))

print("[light 的 _distance 分布]")
for v, c in d_light.most_common():
    print("  %-10s %4d 个" % (v, c))
print("\n[light_spot 的 _distance 分布]")
for v, c in d_spot.most_common():
    print("  %-10s %4d 个" % (v, c))

print("\n[缺 _lightHDR 的 %d 个实体]" % len(no_hdr))
for row in no_hdr:
    print("  classname=%-10s _light=%-22s _distance=%-8s style=%s" % row)