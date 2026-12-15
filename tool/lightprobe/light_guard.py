# -*- coding: utf-8 -*-
"""灯 origin 硬约束（R557）：落点必须在全图 AABB 内，且 z ≤ 天空盒顶 − 32u。

两条一起上：
  根因修复 —— 射线一律走 raycast_fast.cast_ex()，命中 Tools/toolsskybox 跳过继续深入；
  兜底     —— 无论落点怎么来的，写进 VMF 前用本模块的 clamp()/audit() 拦一遍。
            兜底不替代根因（换张图天空盒高度不同就会再漏），只是最后一道闸。

用法（审计）: python light_guard.py <vmf> [--write-fixed <out.vmf>]
"""
import re
import sys

import numpy as np

SKY = ("Tools/toolsskybox", "tools/toolsskybox", "TOOLS/TOOLSSKYBOX")
SKY_MARGIN = 32.0        # 天空盒顶以内 32u 才算安全


def world_aabb(brushes):
    P = np.vstack([f["pts"] for b in brushes for f in b["faces"]])
    return P.min(axis=0), P.max(axis=0)


def sky_top(brushes):
    """天空盒的最高 z（没有天空盒面就返回 None）"""
    zs = [f["pts"][:, 2].max() for b in brushes for f in b["faces"]
          if f["mat"] in SKY and len(f["pts"])]
    return float(max(zs)) if zs else None


def load(vmf):
    sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
    import brush_faces as BF
    brushes = BF.parse_faces(vmf)
    lo, hi = world_aabb(brushes)
    return brushes, lo, hi, sky_top(brushes)


def in_bounds(p, lo, hi, zcap=None):
    p = np.asarray(p, float)
    if (p < lo - 1e-6).any() or (p > hi + 1e-6).any():
        return False
    if zcap is not None and p[2] > zcap + 1e-6:
        return False
    return True


def zcap_of(hi, st):
    """高度上限：天空盒顶 − 32；没有天空盒就用全图顶 − 32"""
    return (st if st is not None else hi[2]) - SKY_MARGIN


def clamp(p, lo, hi, zcap):
    q = np.array([min(max(p[k], lo[k]), hi[k]) for k in range(3)], float)
    q[2] = min(q[2], zcap)
    return q


def parse_lights_with_pos(vmf):
    """返回 [(origin, 行号)]，只取 classname=light 的顶层实体。

    坑：不能用 `entity\\s*\\{(.*?)\\n\\t\\}` 这种非贪婪匹配 —— 它会停在实体内部第一个
    `\\n\\t}`（即某个 side 的结尾），于是只数出 35 个实体。必须按花括号深度配对。
    """
    txt = open(vmf, "rb").read().decode("utf-8", "replace")
    out = []
    for m in re.finditer(r'(?m)^entity[ \t]*$', txt):
        s = txt.index("{", m.end())
        d, j = 0, s
        while j < len(txt):
            if txt[j] == "{":
                d += 1
            elif txt[j] == "}":
                d -= 1
                if d == 0:
                    break
            j += 1
        b = txt[s:j + 1]
        if not re.search(r'"classname"\s+"light"', b):
            continue
        om = re.search(r'"origin"\s+"([^"]+)"', b)
        if not om:
            continue
        p = [float(x) for x in om.group(1).split()[:3]]
        out.append((p, txt[:m.start()].count("\n") + 1))
    return out


def audit(vmf, verbose=True):
    brushes, lo, hi, st = load(vmf)
    zcap = zcap_of(hi, st)
    L = parse_lights_with_pos(vmf)
    bad = [x for x in L if not in_bounds(x[0], lo, hi, zcap)]
    if verbose:
        print("AABB min=%s max=%s" % (np.round(lo, 1), np.round(hi, 1)))
        print("天空盒顶=%s  z 上限=%.1f" % (st, zcap))
        print("light 实体 %d 个，界外 %d 个" % (len(L), len(bad)))
        from collections import Counter
        if bad:
            c = Counter(round(x[0][2], 2) for x in bad)
            print("界外灯 z 分布:", c.most_common(5))
    return lo, hi, zcap, L, bad


if __name__ == "__main__":
    vmf = sys.argv[1]
    audit(vmf)
    if "--write-fixed" in sys.argv:
        out = sys.argv[sys.argv.index("--write-fixed") + 1]
        txt = open(vmf, "rb").read().decode("utf-8", "replace")
        lo, hi, zcap, L, bad = audit(vmf, verbose=False)
        # 删除界外灯实体（按实体文本块精确删，不碰别的）
        spans = []
        for m in re.finditer(r'entity\s*\{', txt):
            s = m.start()
            i = txt.index("{", s)
            d = 0
            j = i
            while j < len(txt):
                if txt[j] == "{":
                    d += 1
                elif txt[j] == "}":
                    d -= 1
                    if d == 0:
                        break
                j += 1
            b = txt[s:j + 1]
            if re.search(r'"classname"\s+"light"', b):
                om = re.search(r'"origin"\s+"([^"]+)"', b)
                if om:
                    p = [float(x) for x in om.group(1).split()[:3]]
                    if not in_bounds(p, lo, hi, zcap):
                        spans.append((s, j + 1))
        txt2 = txt
        for s, e in sorted(spans, reverse=True):
            txt2 = txt2[:s] + txt2[e:]
        open(out, "w", encoding="utf-8", newline="\n").write(txt2)
        print("已删除 %d 盏界外灯 → %s (%d B)" % (len(spans), out, len(txt2)))