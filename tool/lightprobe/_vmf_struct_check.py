# -*- coding: utf-8 -*-
"""结构体检：确认 VMF 的 side 关键字没有被吞、块结构完好、brick 面尺度分布正确。

用法: python tool/lightprobe/_vmf_struct_check.py <vmf> [参考 vmf]
"""
import re
import sys
from collections import Counter

SIDE_RE = re.compile(rb'(?m)^[ \t]*side[ \t]*\r?\n[ \t]*\{')
SIDE_KEY = re.compile(rb'(?m)^[ \t]*side[ \t]*\r?$')
AXIS_RE = re.compile(rb'"(uaxis|vaxis)"\s+"\[([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)\]\s+([-\d.]+)"')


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


p = sys.argv[1]
buf = open(p, "rb").read()
print("文件:", p, len(buf), "B")
print("花括号平衡:", buf.count(b"{") - buf.count(b"}"), "（应 0）")
print("side 关键字行数:", len(SIDE_KEY.findall(buf)), " side{{ 块数:", len(SIDE_RE.findall(buf)))
print("solid 块数:", len(re.findall(rb'(?m)^[ \t]*solid[ \t]*\r?\n[ \t]*\{', buf)))
print("entity 块数:", len(re.findall(rb'(?m)^entity\s*\r?\n[ \t]*\{', buf)))
print("uaxis 条数:", len(re.findall(rb'"uaxis"', buf)), " vaxis 条数:", len(re.findall(rb'"vaxis"', buf)))

# 全图 scale 分布（按 vaxis 统计，等价于逐轴）
sc = Counter(m.group(6).decode() for m in AXIS_RE.finditer(buf))
print("全图 scale 分布（逐轴）:", dict(sorted(sc.items())))

# brick 面 (u,v) 组合
combo = Counter()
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
    if ax:
        combo[tuple(sorted(g[5].decode() for g in ax))] += 1
print("brick 面 (u,v) 组合:", dict(combo), "合计", sum(combo.values()))

# 与参考文件逐行比对（只看差异行数，证明单变量）
if len(sys.argv) > 2:
    ref = open(sys.argv[2], "rb").read()
    a, b = ref.split(b"\n"), buf.split(b"\n")
    print("\n参考:", sys.argv[2])
    print("行数 %d → %d" % (len(a), len(b)))
    diffs = [i for i in range(min(len(a), len(b))) if a[i] != b[i]]
    print("差异行数:", len(diffs), "（应 = brick 面数×2 = 6592）")
    kinds = Counter()
    for i in diffs:
        x, y = a[i].strip(), b[i].strip()
        kinds[(x.split(b'"')[1] if x.startswith(b'"') else b"?")] += 1
    print("差异行类型:", {k.decode(): v for k, v in kinds.items()})
    for i in diffs[:4]:
        print("  行%d  - %s" % (i + 1, a[i].strip().decode("utf-8", "surrogateescape")))
        print("        + %s" % b[i].strip().decode("utf-8", "surrogateescape"))