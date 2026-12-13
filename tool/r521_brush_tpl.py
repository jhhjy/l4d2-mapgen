# -*- coding: utf-8 -*-
"""用「既有合法刷」做模板来重建三处接缝刷。

背景（实测）：手写的 6 面盒放进空气里仍然被 vbsp 判成
"no visible sides on brush"，说明手写平面点序不合 vbsp 口味；
而把既有世界刷克隆平移后编译完全不报警。
所以这里改成：取图里一块 6 面轴向刷当模板，把它的每个平面点
按「该点在各轴取 min 还是 max」拆成标记，再套到目标盒的 min/max 上。
这是正交仿射变换，法线方向与面序都原样保留，几何必然合法。
"""
import re, os, subprocess
import srctools.bsp as B
import numpy as np

SRC = r'D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover_c32.vmf'
WORK = r'D:\L4D2_Work\_r517\_runs\r521_nav'
GAME = r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'

# 目标盒：与三处接缝一致（z 取整数，避免小数吸附引入偏差）
BOXES = [
    (12808, 'S2_step',    (-3000, 1900, 1400), (-2988, 1925, 1547), 'concrete/concrete_floor_01'),
    (12815, 'S1_platform', (-1910, 1125, 2369), (-1846, 1175, 2420), 'concrete/blacktop_ext_02'),
    (12822, 'S3_tread',   (-1450, 975, 2400), (-1425, 1000, 2440), 'concrete/blacktop_ext_02'),
]

P_RE = re.compile(r'\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)')


def find_block(text, bid):
    i = text.find('"id" "%d"' % bid)
    if i < 0:
        return None, None
    start = text.rfind('\tsolid', 0, i)
    brace = text.find('{', start)
    depth = 0
    j = brace
    while j < len(text):
        if text[j] == '{':
            depth += 1
        elif text[j] == '}':
            depth -= 1
            if depth == 0:
                break
        j += 1
    return text[start:j + 1], (start, j + 1)


def find_template(text):
    """扫 world 级 solid，取第一块 6 面且六面均轴向的「既有的」刷当模板"""
    skip = {12808, 12815, 12822}
    for m in re.finditer(r'\n\tsolid\n\t\{', text):
        blk, _ = find_block(text, int(re.search(r'"id" "(\d+)"', text[m.start():m.start() + 80]).group(1)))
        if blk is None:
            continue
        if int(re.search(r'"id" "(\d+)"', blk).group(1)) in skip:
            continue
        planes = re.findall(r'"plane" "([^"]+)"', blk)
        if len(planes) != 6:
            continue
        pset = [[tuple(float(v) for v in g) for g in P_RE.findall(p)] for p in planes]
        ok = True
        for pts in pset:
            if len(pts) != 3:
                ok = False; break
            # 轴向判定：三点在某轴同一取值
            same = [k for k in range(3) if max(p[k] for p in pts) - min(p[k] for p in pts) < 1e-6]
            if len(same) != 1:
                ok = False; break
        if ok:
            return blk, pset
    return None, None


def make_box(tpl_pset, bid, sid, mn, mx, mat):
    """把模板平面点重映射到目标盒；返回 solid 文本"""
    allp = [p for pts in tpl_pset for p in pts]
    tmn = [min(p[k] for p in allp) for k in range(3)]
    tmx = [max(p[k] for p in allp) for k in range(3)]
    out = ['\tsolid', '\t{', '\t\t"id" "%d"' % bid]
    for k, pts in enumerate(tpl_pset):
        new = []
        for p in pts:
            q = []
            for ax in range(3):
                # 该点在此轴是模板的 min 还是 max，就取目标盒的 min / max
                q.append(mn[ax] if abs(p[ax] - tmn[ax]) < 1e-6 else mx[ax])
            new.append(tuple(q))
        out += ['\t\tside', '\t\t{', '\t\t\t"id" "%d"' % (sid + k),
                '\t\t\t"plane" "(%g %g %g) (%g %g %g) (%g %g %g)"' % (new[0] + new[1] + new[2]),
                '\t\t\t"material" "%s"' % mat,
                '\t\t\t"uaxis" "[1 0 0 0] 0.25"', '\t\t\t"vaxis" "[0 1 0 0] 0.25"',
                '\t\t\t"rotation" "0"', '\t\t\t"lightmapscale" "32"',
                '\t\t\t"smoothing_groups" "0"', '\t\t}']
    out += ['\t\teditor', '\t\t{', '\t\t\t"color" "0 180 0"', '\t\t}']
    out += ['\t}']
    return '\n'.join(out)


def main():
    text = open(SRC, encoding='utf-8', errors='replace').read()
    tpl, pset = find_template(text)
    if tpl is None:
        print('没找到 6 面轴向模板刷'); return
    print('模板刷 id', re.search(r'"id" "(\d+)"', tpl).group(1), '面数', len(pset))

    # 先看模板面法线分布，确认六面齐全（±X/±Y/±Z 各一）
    def cross(a, b):
        return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
    for pts in pset:
        n = cross((pts[1][0]-pts[0][0], pts[1][1]-pts[0][1], pts[1][2]-pts[0][2]),
                  (pts[2][0]-pts[0][0], pts[2][1]-pts[0][1], pts[2][2]-pts[0][2]))
        L = max(abs(c) for c in n) or 1
        print('   面法线', tuple(round(c / L, 2) for c in n))

    new_text = text
    for bid, tag, mn, mx, mat in BOXES:
        old, (s, e) = find_block(new_text, bid)
        if old is None:
            print('缺刷', bid); continue
        sid = bid + 1
        new_text = new_text[:s] + make_box(pset, bid, sid, mn, mx, mat) + new_text[e:]
        print('重建', tag, bid, mn, '→', mx)

    dst = os.path.join(WORK, 'c32_tplfix.vmf')
    open(dst, 'w', encoding='utf-8').write(new_text)
    r = subprocess.run([os.path.join(GAME, 'bin', 'vbsp.exe'), '-game', GAME, dst],
                       capture_output=True, text=True, errors='replace')
    warns = [l.strip() for l in r.stdout.splitlines() if 'no visible' in l]
    print('rc=', r.returncode, 'no-visible-sides 告警:', len(warns), warns[:6])
    b = B.BSP(dst[:-4] + '.bsp'); b.read()
    LM = b.lumps[B.BSP_LUMPS.MODELS].data
    print('世界包围盒 min', list(np.frombuffer(LM[:12], '<f4').round(1)),
          'max', list(np.frombuffer(LM[12:24], '<f4').round(1)))


if __name__ == '__main__':
    main()
