# -*- coding: utf-8 -*-
"""诊断：pin4b 里 side 块识别与 brick 计数为何为 0（并给出权威计数）。"""
import re
import sys

VMF = sys.argv[1]
buf = open(VMF, "rb").read()
print("文件:", VMF, len(buf), "B")
print("'coord2map/brick' 出现:", buf.count(b"coord2map/brick"))
print("'\\\\nside' 出现:", buf.count(b"\nside"))
print("'\\n\\tside' 出现:", buf.count(b"\n\tside"))

# 用更宽松的 side 匹配
SIDE_RE = re.compile(rb'(?m)^[ \t]*side[ \t]*\r?\n[ \t]*\{')
print("宽松 side 匹配数:", len(SIDE_RE.findall(buf)))

AXIS_RE = re.compile(rb'"(uaxis|vaxis)"\s+"\[([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)\]\s+([-\d.]+)"')
print("axis 总条数:", len(AXIS_RE.findall(buf)))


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


u_only = {}
combo = {}
pos = 0
n_brick = 0
while True:
    m = SIDE_RE.search(buf, pos)
    if not m:
        break
    lbi = buf.index(b"{", m.start())
    rbi = match_brace(buf, lbi)
    body = buf[lbi:rbi + 1]
    pos = rbi + 1
    if b'"material" "coord2map/brick"' not in body:
        continue
    n_brick += 1
    ax = AXIS_RE.findall(body)
    for g in ax:
        if g[0] == b"uaxis":
            u_only[g[5].decode()] = u_only.get(g[5].decode(), 0) + 1
    c = tuple(sorted(g[5].decode() for g in ax))
    combo[c] = combo.get(c, 0) + 1

print("\nbrick 面数:", n_brick)
print("u 轴 scale 分布:", u_only)
print("(u,v) 组合:", combo)