# -*- coding: utf-8 -*-
"""pin11fix（主代理修）与 pin12（我重出）是否语义等价：比 791 个灯 origin 的集合。"""
import re

P = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11fix\golden_medium_wall_pin11fix.vmf"
Q = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin12\golden_medium_wall_pin12.vmf"


def lights(p):
    t = open(p, "rb").read().decode("utf-8", "replace")
    # 只取 _light 第四值 70 的灯
    out = []
    for m in re.finditer(r'entity\s*\{[^{}]*?"_light"\s+"([^"]+)"[^{}]*?\}', t, re.S):
        pass
    # 用不依赖花括号的方式：按 origin + 后续 _light 配对
    for m in re.finditer(r'"origin"\s+"([^"]+)"\s*\n\s*"_light"\s+"255 245 225 (\d+)"', t):
        out.append((m.group(1), int(m.group(2))))
    return out


a = lights(P)
b = lights(Q)
sa = set(x[0] for x in a if x[1] == 70)
sb = set(x[0] for x in b if x[1] == 70)
print("pin11fix 70 亮度灯 = %d，唯一 origin = %d" % (len([x for x in a if x[1] == 70]), len(sa)))
print("pin12    70 亮度灯 = %d，唯一 origin = %d" % (len([x for x in b if x[1] == 70]), len(sb)))
print("交集 = %d，仅 pin12 有 = %d，仅 pin11fix 有 = %d" % (len(sa & sb), len(sb - sa), len(sa - sb)))