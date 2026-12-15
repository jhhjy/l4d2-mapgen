# -*- coding: utf-8 -*-
"""pin10 / pin10c 回读（R555 要求的四项 + 结构）。"""
import re
import sys

for tag, P in (("pin10", r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10\golden_medium_wall_pin10.vmf"),
               ("pin10c", r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin10c\golden_medium_wall_pin10c.vmf")):
    txt = open(P, "rb").read().decode("utf-8", "replace")


    def ent(t):
        out = []
        for m in re.finditer(r'\bentity\s*\{', t):
            s = t.index('{', m.start())
            d = 0
            for i in range(s, len(t)):
                if t[i] == '{':
                    d += 1
                elif t[i] == '}':
                    d -= 1
                    if d == 0:
                        out.append(t[s:i + 1])
                        break
        return out


    def kv(b, k):
        m = re.search(r'"%s"\s+"([^"]*)"' % k, b)
        return m.group(1).strip() if m else None


    lights = []
    for b in ent(txt):
        if kv(b, "classname") in ("light", "light_spot"):
            lights.append((kv(b, "_light"), kv(b, "_distance")))
    from collections import Counter
    c = Counter(l[0] for l in lights)
    print("== %s ==" % tag)
    print("  点光源总数 %d" % len(lights))
    print("  255 245 225 70 的灯（R555 新灯）: %d" % c.get("255 245 225 70", 0))
    print("  255 240 210 30 的灯（兜底 6 灯）: %d" % c.get("255 240 210 30", 0))
    print("  255 240 210 20 的灯（pin9 降亮残留）: %d" % c.get("255 240 210 20", 0))
    print("  solid=%d side=%d 花括号=%+d 引号>4 的行=%d" % (
        len(re.findall(r'(?m)^[ \t]*solid[ \t]*\r?$', txt)),
        len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', txt)),
        txt.count("{") - txt.count("}"),
        sum(1 for l in txt.splitlines() if l.count('"') > 4)))
    print("  SetAutoExposureMin/Max 行:", [l.strip() for l in txt.splitlines() if "SetAutoExposureMin" in l or "SetAutoExposureMax" in l])