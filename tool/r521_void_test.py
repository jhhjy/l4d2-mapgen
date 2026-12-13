# -*- coding: utf-8 -*-
"""空域测试：把两块刷放到地图外的空气里再编译，看 vbsp 是否仍报
"no visible sides"。
- 刷 A：我们手写的那块 6 面封闭盒（同尺寸，平移到 3000 区）
- 刷 B：既有世界刷 id=2（5 面开底板）的克隆，平移到 5000 区
两者都不与地图实体相交，若只有 A 报警，则问题在手写块本身。
"""
import re, os, subprocess

GAME = r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
WORK = r'D:\L4D2_Work\_r517\_runs\r521_nav'
SRC = os.path.join(WORK, 'r521_c32_noins.vmf')

P_RE = re.compile(r'\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)')


def find_block(text, bid):
    i = text.find('"id" "%d"' % bid)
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


def clone_shift(text, bid, dx, dy, dz, new_base):
    """复制某个 solid，整体平移，并把所有 id 换成新号（刷 id 与面 id 连续编号）"""
    blk, _ = find_block(text, bid)
    ids = [int(v) for v in re.findall(r'"id" "(\d+)"', blk)]

    def shift(m):
        return '(%s %s %s)' % (('%g' % (float(m.group(1)) + dx)),
                               ('%g' % (float(m.group(2)) + dy)),
                               ('%g' % (float(m.group(3)) + dz)))
    blk = P_RE.sub(shift, blk)
    for k, old in enumerate(ids):
        blk = blk.replace('"id" "%d"' % old, '"id" "%d"' % (new_base + k), 1)
    return blk


def our_box(bid, sid, mn, mx):
    """手写 6 面盒（与 S2_step 同写法，仅坐标不同）"""
    x0, y0, z0 = mn
    x1, y1, z1 = mx
    faces = [
        ('concrete/concrete_floor_01', [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1)]),
        ('TOOLS/TOOLSNODRAW', [(x0, y1, z0), (x1, y1, z0), (x0, y0, z0)]),
        ('concrete/concrete_floor_01', [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1)]),
        ('concrete/concrete_floor_01', [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1)]),
        ('concrete/concrete_floor_01', [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1)]),
        ('concrete/concrete_floor_01', [(x0, y1, z0), (x1, y1, z1), (x1, y1, z0)]),
    ]
    out = ['\tsolid', '\t{', '\t\t"id" "%d"' % bid]
    for k, (mat, pts) in enumerate(faces):
        out += ['\t\tside', '\t\t{', '\t\t\t"id" "%d"' % (sid + k),
                '\t\t\t"plane" "(%s) (%s) (%s)"' % tuple('%g %g %g' % p for p in pts),
                '\t\t\t"material" "%s"' % mat,
                '\t\t\t"uaxis" "[1 0 0 0] 0.25"', '\t\t\t"vaxis" "[0 1 0 0] 0.25"',
                '\t\t\t"rotation" "0"', '\t\t\t"lightmapscale" "32"',
                '\t\t\t"smoothing_groups" "0"', '\t\t}']
    out += ['\t\teditor', '\t\t{', '\t\t\t"color" "0 180 0"', '\t\t}']
    out += ['\t}']
    return '\n'.join(out)


def main():
    text = open(SRC, encoding='utf-8', errors='replace').read()
    blk_ours = our_box(900001, 900002, (3000, 3000, 3000), (3012, 3025, 3147))
    blk_old = clone_shift(text, 2, 5000, 5000, 5000, 900101)
    # 插到 world 里最后一个 solid 之后
    last, (_, end) = find_block(text, 2)  # 占位
    # 找最后一个 \tsolid 的结束位置
    pos = text.rfind('\n\tsolid\n\t{')
    brace = text.find('{', pos)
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
    text2 = text[:j + 1] + '\n' + blk_ours + '\n' + blk_old + text[j + 1:]
    dst = os.path.join(WORK, 'void_test.vmf')
    open(dst, 'w', encoding='utf-8').write(text2)
    r = subprocess.run([os.path.join(GAME, 'bin', 'vbsp.exe'), '-game', GAME, dst],
                       capture_output=True, text=True, errors='replace')
    msgs = [l for l in r.stdout.splitlines() if 'no visible' in l]
    print('rc=', r.returncode)
    print('告警条数:', len(msgs))
    for m in sorted(set(msgs)):
        print('  ', m.strip())
    import srctools.bsp as B, numpy as np
    b = B.BSP(dst[:-4] + '.bsp'); b.read()
    LM = b.lumps[B.BSP_LUMPS.MODELS].data
    print('世界包围盒 min', list(np.frombuffer(LM[:12], '<f4').round(1)),
          'max', list(np.frombuffer(LM[12:24], '<f4').round(1)))


if __name__ == '__main__':
    main()
