# -*- coding: utf-8 -*-
"""R546 回读：pin4b 的 light_environment 四项原文 + brick 面尺度分布 + 追查 "255 240 210 117" 的出处。"""
import re
import sys

VMF = sys.argv[1] if len(sys.argv) > 1 else r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin4b\golden_medium_wall_pin4b.vmf"
buf = open(VMF, "rb").read()
print("文件:", VMF, len(buf), "B")

# 1) light_environment 四项（锚定实体块，不取"文件里第一个 _light"）
key = b'"classname" "light_environment"'
print("light_environment 实体数:", buf.count(key))
ep = buf.index(key)
lb = buf.rfind(b"{", 0, ep)
rb = buf.index(b"}", ep)
blk = buf[lb:rb].decode("utf-8", "surrogateescape")
print("\n[light_environment 原文]")
for line in blk.split("\n"):
    t = line.strip()
    if t.startswith('"_light"') or t.startswith('"_ambient"') or t.startswith('"_lightHDR"') or t.startswith('"_ambientHDR"') or t.startswith('"pitch"'):
        print("  " + t)

# 2) 谁写了 255 240 210 117
print("\n[追查 \"255 240 210 117\"]")
bad = b'"255 240 210 117"'
print("  出现次数:", buf.count(bad))
for m in re.finditer(rb'"255 240 210 117"', buf):
    s = m.start()
    # 往前找最近的 classname
    prev = buf.rfind(b'"classname"', 0, s)
    if prev == -1:
        prev = 0
    cm = re.search(rb'"classname"\s+"([^"]*)"', buf[prev:s + 40])
    # 取该实体块内的 _light 行
    line_start = buf.rfind(b"\n", 0, s)
    line_end = buf.index(b"\n", s)
    print("   offset=%d  classname=%s  行=%s"
          % (s, cm.group(1).decode() if cm else "?", buf[line_start:line_end].decode("utf-8", "surrogateescape").strip()))

# 3) brick 面尺度分布（u 轴单独统计 + 面级组合）
SIDE_RE = re.compile(rb'(?m)^[ \t]*side[ \t]*\r?\n[ \t]*\{')
AXIS_RE = re.compile(rb'"(uaxis|vaxis)"\s+"\[[-\d.]+ [-\d.]+ [-\d.]+ [-\d.]+\]\s+([-\d.]+)"')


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


u_only = {}
face_combo = {}
pos = 0
while True:
    m = SIDE_RE.search(buf, pos)
    if not m:
        break
    lbi = buf.index(b"{", m.start())
    rbi = match_brace(buf, lbi)
    body = buf[lbi:rbi + 1]
    pos = rbi + 1
    if b"coord2map/brick" not in body:
        continue
    ax = AXIS_RE.findall(body)
    for kind, sc in ax:
        if kind == b"uaxis":
            u_only[sc.decode()] = u_only.get(sc.decode(), 0) + 1
    combo = tuple(sorted(sc.decode() for _k, sc in ax))
    face_combo[combo] = face_combo.get(combo, 0) + 1

print("\n[brick 面] u 轴 scale 分布:", u_only)
print("[brick 面] (u,v) 组合分布:", face_combo)
print("brick 面合计:", sum(face_combo.values()))