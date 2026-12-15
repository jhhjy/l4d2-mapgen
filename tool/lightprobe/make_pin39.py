# -*- coding: utf-8 -*-
"""R562 → pin39：把 R562 的三处改动从 pin37 重放到 pin39（pin37 只读，一个字节不动）

背景：R562 原本做在 pin35，但 pin35 目录随后被灯光收口征用并覆盖，故改基版到 pin37
（pin37 = pin34 + D6_02 补光两处 + 撤 D3_05 四盏灯，已在 02:18 编译、正在拍 216）。

改动清单（逐条断言，越界即中止，不写文件）
  A) 696 面 coord2map/window_glass_lit → coord2map/window_glass_lit2
  B) 284 面 coord2map/roof            → coord2map/roof_shingle
  C) 这 284 面的 uaxis/vaxis scale 0.8 → 0.375（一格 409.6u → 192u，一行瓦 0.61m）
其余字节一个不动：所有改动都落在被匹配的那个 side 块内部，块边界外逐字节原样拼接。
"""
import re
import os

SRC = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin37\golden_medium_wall_pin37.vmf"
DST_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin39"
DST = os.path.join(DST_DIR, "golden_medium_wall_pin39.vmf")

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

# —— 改动前：基版必须"干净"（没有已被替换过的材质），否则说明拿错了基版 ——
assert text.count('"material" "%s"' % GLASS_NEW) == 0, "pin37 已含 glass_lit2，基版不对"
assert text.count('"material" "%s"' % ROOF_NEW) == 0, "pin37 已含 roof_shingle，基版不对"
n_solid_before = len(blocks(text, "solid"))
n_side_before = len(sub_blocks(text, 0, len(text) - 1, "side"))
assert n_solid_before == 4544, n_solid_before
assert n_side_before == 25848, n_side_before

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
assert len(blocks(new_text, "solid")) == 4544, "solid 数变了"
assert len(sub_blocks(new_text, 0, len(new_text) - 1, "side")) == 25848, "side 数变了"

# 只允许"A/B/C 三类行"不同：逐行比对，差异行数必须正好 696+284+568
old_lines = text.split("\n")
new_lines = new_text.split("\n")
diff = [i for i in range(len(old_lines)) if old_lines[i] != new_lines[i]]
assert len(diff) == 696 + 284 + 568, len(diff)
print("逐行 diff 差异行 %d 行（== 696 玻璃 + 284 屋面 + 568 轴）" % len(diff))

os.makedirs(DST_DIR, exist_ok=True)
open(DST, "wb").write(new_text.encode("latin-1"))
print("写入 %s (%d B，原 %d B，差 %d B)" % (DST, len(new_text), len(text), len(new_text) - len(text)))