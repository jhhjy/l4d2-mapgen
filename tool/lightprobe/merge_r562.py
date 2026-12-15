# -*- coding: utf-8 -*-
"""把 R562（玻璃/屋面观感）的三处改动重放到任意基版上（基版只读）。

与 make_pin39.py 完全同一套规则与断言，唯一区别是 in/out 走命令行，
以便把 R562 叠到灯光已经收口的 pin41 上（pin43 = pin41 灯光 + R562 观感）。

改动清单（逐条断言，越界即中止，不写文件）
  A) 696 面 coord2map/window_glass_lit → coord2map/window_glass_lit2
  B) 284 面 coord2map/roof            → coord2map/roof_shingle
  C) 这 284 面的 uaxis/vaxis scale 0.8 → 0.375

用法:
  python merge_r562.py <in.vmf> <out.vmf>
"""
import re
import os
import sys

GLASS_OLD, GLASS_NEW = "coord2map/window_glass_lit", "coord2map/window_glass_lit2"
ROOF_OLD, ROOF_NEW = "coord2map/roof", "coord2map/roof_shingle"
ROOF_SCALE_OLD, ROOF_SCALE_NEW = "0.8", "0.375"
N_GLASS, N_ROOF, N_SCALE = 696, 284, 568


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


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    src, dst = sys.argv[1], sys.argv[2]
    text = open(src, 'rb').read().decode('latin-1')

    # 改动前：基版必须"干净"
    assert text.count('"material" "%s"' % GLASS_NEW) == 0, "基版已含 glass_lit2，拿错了"
    assert text.count('"material" "%s"' % ROOF_NEW) == 0, "基版已含 roof_shingle，拿错了"
    n_solid_before = len(blocks(text, "solid"))
    n_side_before = len(sub_blocks(text, 0, len(text) - 1, "side"))
    print("基版 solid=%d side=%d" % (n_solid_before, n_side_before))

    edits = []
    n_glass = n_roof = n_scale = 0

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
                        raise SystemExit("屋面 scale 不是 %s：%s" % (ROOF_SCALE_OLD, m.group(0)))
                    k[0] += 1
                    return m.group(1) + ROOF_SCALE_NEW + m.group(3)

                new = AX.sub(repl, new)
                if k[0] != 2:
                    raise SystemExit("屋面面轴数不是 2：%d" % k[0])
                n_scale += k[0]
                edits.append((sb, se + 1, new))
                n_roof += 1

    print("命中：玻璃 %d / 屋面 %d（改轴 %d）" % (n_glass, n_roof, n_scale))
    assert n_glass == N_GLASS and n_roof == N_ROOF and n_scale == N_SCALE, "命中数与定案不符"

    edits.sort()
    out, prev = [], 0
    for (a, b, new) in edits:
        assert a >= prev, (a, prev)
        out.append(text[prev:a])
        out.append(new)
        prev = b
    out.append(text[prev:])
    new_text = "".join(out)

    assert new_text.count('"material" "%s"' % GLASS_OLD) == 0
    assert new_text.count('"material" "%s"' % ROOF_OLD) == 0
    assert new_text.count('"material" "%s"' % GLASS_NEW) == n_glass
    assert new_text.count('"material" "%s"' % ROOF_NEW) == n_roof
    assert len(blocks(new_text, "solid")) == n_solid_before, "solid 数变了"
    assert len(sub_blocks(new_text, 0, len(new_text) - 1, "side")) == n_side_before, "side 数变了"

    old_lines, new_lines = text.split("\n"), new_text.split("\n")
    assert len(old_lines) == len(new_lines), "行数变了"
    diff = [i for i in range(len(old_lines)) if old_lines[i] != new_lines[i]]
    assert len(diff) == N_GLASS + N_ROOF + N_SCALE, len(diff)
    print("逐行 diff %d 行（== 696+284+568）" % len(diff))

    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(new_text.encode('latin-1'))
    print("写入 %s（%d B，原 %d B，差 %+d B）" % (dst, len(new_text), len(text), len(new_text) - len(text)))
    return 0


if __name__ == '__main__':
    sys.exit(main())