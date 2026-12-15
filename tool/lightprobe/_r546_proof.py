# -*- coding: utf-8 -*-
"""R546 复核（关键）：把 `_light` 的每一处出处连实体 classname 一起列出来，
证明 light_environment 的 `_light` 到底是 220 还是 117；并回答"208 面 0.25 是什么"。

用法:
  python tool/lightprobe/_r546_proof.py <pin4b.vmf> --entities
  python tool/lightprobe/_r546_proof.py <pin4.vmf>  --brick025
"""
import math
import re
import sys
from collections import Counter

VMF = sys.argv[1]
TGT = sys.argv[3] if len(sys.argv) > 3 else "0.25"
MODE = sys.argv[2] if len(sys.argv) > 2 else "--entities"
buf = open(VMF, "rb").read()
print("文件:", VMF, len(buf), "B\n")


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
    raise RuntimeError("unbalanced")


def top_entities(b):
    """按出现顺序列出所有 entity 块 (classname, lb, rb)"""
    out = []
    for m in re.finditer(rb'(?m)^entity\s*\r?\n[ \t]*\{', b):
        lb = b.index(b"{", m.start())
        rb = match_brace(b, lb)
        cm = re.search(rb'"classname"\s+"([^"]*)"', b[lb:rb])
        out.append((cm.group(1).decode() if cm else "?", m.start(), lb, rb))
    return out


if MODE == "--entities":
    ents = top_entities(buf)
    print("entity 块总数:", len(ents))
    idx = 0
    print("\n按文件顺序，前 12 个带 `_light` 的实体：")
    for cls, start, lb, rb in ents:
        body = buf[lb:rb]
        if b'"_light"' not in body:
            continue
        idx += 1
        if idx > 12:
            break
        line = buf.count(b"\n", 0, start) + 1
        lm = re.search(rb'"_light"\s+"([^"]*)"', body)
        am = re.search(rb'"_ambient"\s+"([^"]*)"', body)
        print("  #%-2d classname=%-22s 起始行=%-8d _light=%-22s _ambient=%s"
              % (idx, cls, line,
                 lm.group(1).decode() if lm else "-",
                 am.group(1).decode() if am else "-"))

    # light_environment 精确上下文
    print("\n[light_environment 原文上下文（±2 行）]")
    for cls, start, lb, rb in ents:
        if cls != "light_environment":
            continue
        line = buf.count(b"\n", 0, start) + 1
        ls = buf.rfind(b"\n", 0, start)
        le = buf.index(b"\n", rb + 60)
        seg = buf[start:rb].decode("utf-8", "surrogateescape").split("\n")
        print("  实体起始行 %d" % line)
        for s in seg:
            t = s.strip()
            if t:
                print("    " + t)
        break

    print("\n[全图 \"255 240 210 117\" 归属统计]")
    owners = Counter()
    for m in re.finditer(rb'"255 240 210 117"', buf):
        p = m.start()
        owner = "?"
        for cls, start, lb, rb in ents:
            if lb <= p <= rb:
                owner = cls
                break
        owners[owner] += 1
    print("  ", dict(owners))

elif MODE == "--brick025":
    SIDE_RE = re.compile(rb'(?m)^[ \t]*side[ \t]*\r?\n[ \t]*\{')
    AXIS_RE = re.compile(rb'"(uaxis|vaxis)"\s+"\[[-\d.]+ [-\d.]+ [-\d.]+ [-\d.]+\]\s+([-\d.]+)"')
    faces = []
    pos = 0
    while True:
        m = SIDE_RE.search(buf, pos)
        if not m:
            break
        lb = buf.index(b"{", m.start())
        rb = match_brace(buf, lb)
        body = buf[lb:rb + 1]
        pos = rb + 1
        if b'"material" "coord2map/brick"' not in body:
            continue
        ax = AXIS_RE.findall(body)
        if not ax:
            continue
        scales = tuple(sorted(g[1].decode() for g in ax))
        pm = re.search(rb'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"', body)
        if not pm:
            continue
        v = [float(x) for x in pm.groups()]
        p1, p2, p3 = v[0:3], v[3:6], v[6:9]
        u = [p2[i] - p1[i] for i in range(3)]
        w = [p3[i] - p1[i] for i in range(3)]
        n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
        ln = math.sqrt(sum(c * c for c in n)) or 1
        nz = abs(n[2] / ln)
        ctr = [(p1[i] + p2[i] + p3[i]) / 3 for i in range(3)]
        faces.append((scales, nz, ctr, buf.count(b"\n", 0, m.start()) + 1))

    print("brick 面总数:", len(faces))
    print("按 (u,v) 组合统计:", Counter(f[0] for f in faces))
    print("\n其中 scale 含 0.25 的面（208 那一批）明细：")
    sub = [f for f in faces if f[0] == (TGT, TGT)]
    print("  数量:", len(sub))
    for scales, nz, ctr, line in sub[:25]:
        kind = "竖直" if nz < 0.3 else ("水平" if nz > 0.7 else "斜面")
        print("  行%-8d %-4s z=%7.0f 中心=(%8.0f,%8.0f,%7.0f)" % (line, kind, ctr[2], ctr[0], ctr[1], ctr[2]))
    if sub:
        zs = sorted(f[2][2] for f in sub)
        print("  z 范围: %.0f .. %.0f（中位 %.0f）" % (zs[0], zs[-1], zs[len(zs) // 2]))
    others = [f for f in faces if f[0] not in (("0.25", "0.25"), ("1", "1"))]
    print("\n其它组合（非 1.0、非全 0.25）:", len(others))
    for scales, nz, ctr, line in others[:10]:
        print("  ", scales, "z=%.0f" % ctr[2], "行%d" % line)
