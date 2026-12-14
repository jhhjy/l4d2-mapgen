#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R535-9 P0：查"天空盒 brush 的封顶高度 vs 建筑顶高"

假设：位移面版把地形抬高了 → 建筑整体上移 → 楼顶捅出天空盒封顶 →
那部分面在"世界之外"，vrad 打不出光 → 立面/楼顶纯黑（含"下"视全黑：镜头在封顶之上，
看到的是天空盒背面）。楔形版地形低、楼没捅出去，所以有光。

只读 VMF，不编译。判定标准：所有 toolsskybox 面所在 solid 的 z 范围，与
cinderwall02 / coord2map/facade* / roof 面的最高 z 比较。
"""
import collections
import re
import sys

SKY = "tools/toolsskybox"


def solids_of(text):
    """按独立成行的 solid 切块，返回 [(各面材质集合, zmin, zmax)]"""
    out = []
    for m in re.finditer(r'(?m)^[ \t]*solid[ \t]*$', text):
        i = text.find("{", m.end())
        d, j = 0, i
        while j < len(text):
            if text[j] == "{":
                d += 1
            elif text[j] == "}":
                d -= 1
                if d == 0:
                    break
            j += 1
        blk = text[i:j + 1]
        mats = set(x.lower() for x in re.findall(r'"material"\s+"([^"]+)"', blk))
        zs = []
        for pm in re.finditer(r'"plane"\s*"([^"]*)"', blk):
            for pt in re.findall(r'\(([^)]*)\)', pm.group(1)):
                try:
                    zs.append(float(pt.split()[2]))
                except Exception:
                    pass
        if zs:
            out.append((mats, min(zs), max(zs), blk))
    return out


def report(path, label):
    text = open(path, "rb").read().decode("utf-8", "replace").lstrip("\ufeff")
    sols = solids_of(text)
    sky = [(lo, hi) for (m, lo, hi, _) in sols if m and all(SKY in x or x.startswith("tools/") for x in m)]
    print(f"===== {label}  ({len(sols)} solids)")
    if sky:
        print(f"  纯工具面 solid 共 {len(sky)} 个；z 范围 = [{min(s[0] for s in sky):.0f}, {max(s[1] for s in sky):.0f}]")
    # 天空面（含 skybox 但不纯是工具面）也统计
    sky2 = [(lo, hi) for (m, lo, hi, _) in sols if SKY in m]
    print(f"  含 toolsskybox 的 solid {len(sky2)} 个；z 上限 = {max(h for _, h in sky2):.0f}" if sky2 else "  无 toolsskybox")
    # 建筑面最高点
    wallz, roofz = [], []
    for (m, lo, hi, _) in sols:
        if any("cinderwall" in x or "facade" in x for x in m):
            wallz.append(hi)
        if any("coord2map/roof" in x or "shingles" in x for x in m):
            roofz.append(hi)
    print(f"  立面类 solid 最高 z = {max(wallz):.0f}（{len(wallz)} 个）" if wallz else "  无立面类")
    print(f"  屋顶类 solid 最高 z = {max(roofz):.0f}（{len(roofz)} 个）" if roofz else "  无屋顶类")
    if sky2:
        ceil = max(h for _, h in sky2)
        over = [z for z in wallz + roofz if z > ceil]
        print(f"  → 高于天空盒顶({ceil:.0f})的建筑 solid 数：{len(over)}" + (f"，最高 {max(over):.0f}" if over else ""))
    return sky2


def main():
    a = r"D:\L4D2_Work\_r526\pending\_r533_medium\golden_medium.vmf"
    b = r"D:\L4D2_Work\_r526\pending\_r534_medium\golden_medium.vmf"
    report(a, "A 楔形基线")
    print()
    report(b, "B 位移面首图")
    return 0


if __name__ == "__main__":
    sys.exit(main())