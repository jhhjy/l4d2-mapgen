# -*- coding: utf-8 -*-
"""R562：从 pin34 派生 pin35（只改材质名与屋面 UV scale，不动任何几何）

改动清单（逐条断言，越界即中止，不写文件）
  A) 696 面 coord2map/window_glass_lit → coord2map/window_glass_lit2
  B) 284 面 coord2map/roof            → coord2map/roof_shingle
  C) 这 284 面的 uaxis/vaxis scale 0.8 → 0.375（一格 409.6u → 192u，一行瓦 0.61m）
其余字节一个不动：所有改动都落在被匹配的那个 side 块内部，块边界外逐字节原样拼接。
"""
import re
import sys

SRC = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin34\golden_medium_wall_pin34.vmf"
DST = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin35\golden_medium_wall_pin35.vmf"

GLASS_OLD, GLASS_NEW = "coord2map/window_glass_lit", "coord2map/window_glass_lit2"
ROOF_OLD, ROOF_NEW = "coord2map/roof", "coord2map/roof_shingle"
ROOF_SCALE_OLD, ROOF_SCALE_NEW = "0.8", "0.375"

text = open(SRC, "rb").read().decode("latin-1")     # latin-1 往返无损

def blocks(t, kw):
    out = []
    for m in re.finditer(r'(?m)^[ \t]*' + kw + r'[ \t]*$', t):
        i = t.find('{', m.end())
        d, j = 0, i
        while j < len(t):
            if t[j] == '{':
                d += 1
            elif t[j] == '}':
                d -= 1
                if d == 0:
                    break
            j += 1
        out.append((m.start(), i, j))
    return out

def sub_blocks(t, a, b, kw):
    out = []
    for m in re.finditer(r'(?m)^[ \t]*' + kw + r'[ \t]*$', t[a:b + 1]):
        i = t.find('{', a + m.end())
        d, j = 0, i
        while j < len(t):
            if t[j] == '{':
                d += 1
            elif t[j] == '}':
                d -= 1
                if d == 0:
                    break
            j += 1
        out.append((a + m.start(), i, j))
    return out

AX = re.compile(r'("(?:u|v)axis"\s*"\[[^\]]*\]\s*)([-\d.eE+]+)(")')

edits = []          # (start, end, newtext)
n_glass = n_roof = n_scale = 0
roof_sides = []

for (s0, ob, cb) in blocks(text, "solid"):
    for (t0, sb, se) in sub_blocks(text, ob, cb, "side"):
        body = text[sb:se + 1]
        if '"material" "%s"' % GLASS_OLD in body:
            new = body.replace('"material" "%s"' % GLASS_OLD, '"material" "%s"' % GLASS_NEW)
            edits.append((sb, se + 1, new))
            n_glass += 1
        elif '"material" "%s"' % ROOF_OLD in body:
            new = body.replace('"material" "%s"' % ROOF_OLD, '"material" "%s"' % ROOF_NEW)
            k = [0]

            def repl(m):
                if m.group(2) != ROOF_SCALE_OLD:
                    raise SystemExit("屋面面的 scale 不是 %s：%s" % (ROOF_SCALE_OLD, m.group(0)))
                k[0] += 1
                return m.group(1) + ROOF_SCALE_NEW + m.group(3)

            new = AX.sub(repl, new)
            if k[0] != 2:
                raise SystemExit("屋面面轴数不是 2：%d" % k[0])
            n_scale += k[0]
            edits.append((sb, se + 1, new))
            n_roof += 1
            roof_sides.append(new)

print("命中：玻璃 %d 面 / 屋面 %d 面（改轴 %d 条）" % (n_glass, n_roof, n_scale))
assert n_glass == 696, n_glass
assert n_roof == 284, n_roof
assert n_scale == 568, n_scale

edits.sort()
out, prev = [], 0
for (a, b, new) in edits:
    assert a >= prev, (a, prev)
    out.append(text[prev:a])
    out.append(new)
    prev = b
out.append(text[prev:])
new_text = "".join(out)

# —— 全局断言 ——
assert new_text.count('"material" "%s"' % GLASS_OLD) == 0
assert new_text.count('"material" "%s"' % ROOF_OLD) == 0
assert new_text.count('"material" "%s"' % GLASS_NEW) == n_glass
assert new_text.count('"material" "%s"' % ROOF_NEW) == n_roof
assert new_text.count("\n") == text.count("\n"), "行数变了"
assert len(blocks(new_text, "solid")) == len(blocks(text, "solid")), "solid 数变了"

open(DST, "wb").write(new_text.encode("latin-1"))
print("写入 %s (%d B，原 %d B，差 %d B)" % (DST, len(new_text), len(text), len(new_text) - len(text)))
