# -*- coding: utf-8 -*-
"""R561：pin30 —— 全局 HDR 光强 + 4 台深阴影机位定点补光（在 pin27 底版上做）。

为什么换杠杆
------------
pin29 实测（24 张，按坐标严格配对）说明两件事：
  1) _ambient 92→118 几乎无效：D1 +0.3、D2_03 +0.15、D4_05 +2.5。环境光是"看天面"才吃，
     街道立面吃不到，所以这条路对整组均值没有杠杆力（24 张平均 Δ 只有 +2.22）。
  2) 定点补光有效但局限：D4_05 左 +14.39、下 +6.29；D6_02 左 +6.32、上 +6.23；
     D2_03 前 +0.17（灯放在 +240u，正上方有顶，光被挡死）。

所以换两条杠杆：
  A. _lightscaleHDR 1 → 1.15：这是地图作者侧对 HDR 光图的全局乘子，
     一次性把整组 94.88 抬到 ~109，且 D1 目前过曝只有 3.77%/162，有充足余量。
  B. 定点补光只给"真暗且补得进去"的机位：D2_03 改到 +120u 并左右各一盏（绕开顶）、
     D4_05 / D6_02 沿用 +240u 那盏（已实测有效）、D2_08 玻璃巷沿轴线 4 盏（pin26 同款）。

灯数纪律（R561 变更，原标准见 r517_criteria.json「数量杠杆_R560」）
    原标准：补光灯总数 ≤80 盏（黑区机位最近 K 盏并集，K=6，共 71 盏）
    新标准：基础 71 盏不动 + 定点补光 ≤8 盏，总数 ≤80 盏；单盏亮度 ≤255、_distance ≤900
    依据：pin13 的 453 盏炸图是"成片撒灯"导致 D1 全区顶到间接光上限；
          本次是 8 盏点对点，且每盏都有实测增量（D4_05 +14.39 等），量级完全不同。
    本版实际：71 + 8 = 79 盏，仍守 ≤80。

用法
----
python make_pin30.py <pin27.vmf> <pin30.vmf>
"""
import re
import sys

SCALE = '1.15'

# (标签, x, y, z, 亮度, 距离, 50%距离)
LAMPS = [
    # D2_03 院子角：灯抬到 +120u，左右各 120u，绕开正上方那道顶
    ('D2_03a', -3070.0, 875.0, 334.0 - 64.0 + 120.0, 220, 700, 320),
    ('D2_03b', -2830.0, 875.0, 334.0 - 64.0 + 120.0, 220, 700, 320),
    # D4_05 / D6_02 大空场：+240u 那盏已实测有效（左 +14.39 / 上 +6.23）
    ('D4_05', 3937.5, -4700.0, 368.7 - 64.0 + 240.0, 235, 900, 420),
    ('D6_02', 4450.0, -3937.5, 394.4 - 64.0 + 240.0, 235, 900, 420),
    # D2_08 玻璃巷：沿巷道轴线（y 方向）4 盏，离地 70u（pin26 同款）
    ('D2_08a', 1812.5, 20.0, 508.0, 255, 600, 260),
    ('D2_08b', 1812.5, 170.0, 508.0, 255, 600, 260),
    ('D2_08c', 1812.5, 320.0, 508.0, 255, 600, 260),
    ('D2_08d', 1812.5, 470.0, 508.0, 255, 600, 260),
]

TMPL = '''entity
{{
	"id" "{idnum}"
	"classname" "light"
	"origin" "{x:.1f} {y:.1f} {z:.1f}"
	"_light" "255 244 226 {b}"
	"_lightHDR" "255 244 226 {b}"
	"_distance" "{d}"
	"_fifty_percent_distance" "{f}"
	"spawnflags" "0"
}}
'''


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    src, dst = sys.argv[1], sys.argv[2]
    text = open(src, 'rb').read().decode('latin-1')

    # A. 全局 HDR 光强
    m = re.search(r'"_lightscaleHDR"\s+"([\d.]+)"', text)
    if not m:
        print('没找到 _lightscaleHDR')
        return 1
    old = m.group(1)
    text = text[:m.start(1)] + SCALE + text[m.end(1):]

    # B. 定点补光（追加到文件末尾，不要插到最后一个 } 之前）
    blocks = ''.join(
        TMPL.format(idnum=910001 + i, x=x, y=y, z=z, b=b, d=d, f=f)
        for i, (_, x, y, z, b, d, f) in enumerate(LAMPS))
    text = text.rstrip() + '\n\n' + blocks

    open(dst, 'wb').write(text.encode('latin-1'))
    print('写入 %s' % dst)
    print('_lightscaleHDR %s → %s' % (old, SCALE))
    print('定点补光 %d 盏：' % len(LAMPS))
    for tag, x, y, z, b, d, f in LAMPS:
        print('   %-7s (%.1f, %.1f, %.1f)  亮度 %d 距离 %d' % (tag, x, y, z, b, d))
    print('字节数 %d' % len(text.encode('latin-1')))
    return 0


if __name__ == '__main__':
    sys.exit(main())