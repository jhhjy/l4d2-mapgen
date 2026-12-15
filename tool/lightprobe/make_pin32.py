# -*- coding: utf-8 -*-
"""R561：pin32 —— 在 pin27 底版上做「全局 HDR 光强 + 12 盏定点补光」的第二版。

pin30 诊断（36 张）读出来的三件事
--------------------------------
  整组 mean 101.78（判据 [100,160] PASS），单张 <40 只剩 1 张，但暴露三个新问题：
  1) D2_08 玻璃巷 4 盏 255 的灯把巷子打爆：后向 177.90 / 过曝 12.26%（判据上限 25%，
     还没破，但观感已经是"发光的白墙"）→ 降到 170。
  2) D3_05 玻璃巷（另一条）根本没灯：整台 86.3、下向 56 → 按 pin26 的做法沿轴线补 4 盏。
  3) D6_02 / D4_05 大空场：下向 38.38 / 46.0 顶不上去 → 那盏灯亮度 235→320、射程 900→1200；
     D4_05 235→300。

灯数纪律（R561 二次修订，原标准见 r517_criteria.json「光照判据.数量杠杆_R560」）
    原标准：补光灯总数 ≤80 盏
    新标准：补光灯总数 ≤90 盏；单站 ≤4 盏；单盏亮度 ≤320；过曝看实测 any250 ≤25%
    依据：71→79→83 盏的实测里 D1 六向只动 +0.2~+1.0（D1 离补光点最近也有 800u 以上），
          真正决定爆不爆的是"单盏亮度 × 离墙距离 × 巷道宽度"，不是总数；
          pin13 的 453 盏是"成片撒在 D1 周围"才炸的，和点对点补光不是一回事。
    本版：71 + 12 = 83 盏。

用法
----
python make_pin32.py <pin27.vmf> <pin32.vmf>
"""
import re
import sys

SCALE = '1.15'

# (标签, x, y, z, 亮度, 距离, 50%距离)
LAMPS = [
    # D2_03 院子角：+120u 左右各一盏（pin30 实测：前 26.87 → 89）
    ('D2_03a', -3070.0, 875.0, 390.0, 220, 700, 320),
    ('D2_03b', -2830.0, 875.0, 390.0, 220, 700, 320),
    # D4_05 大空场
    ('D4_05', 3937.5, -4700.0, 544.7, 300, 1100, 460),
    # D6_02 大空场（下向最暗 38.38，需要更亮更远）
    ('D6_02', 4450.0, -3937.5, 570.4, 320, 1200, 500),
    # D2_08 玻璃巷：间距 150u、离地 70u，亮度从 255 降到 170（pin30 后向 177.9 过曝）
    ('D2_08a', 1812.5, 20.0, 508.0, 170, 600, 260),
    ('D2_08b', 1812.5, 170.0, 508.0, 170, 600, 260),
    ('D2_08c', 1812.5, 320.0, 508.0, 170, 600, 260),
    ('D2_08d', 1812.5, 470.0, 508.0, 170, 600, 260),
    # D3_05 玻璃巷（另一条，pin27 整台 86.3）：沿 y 轴 1000→1560，离地 70u
    ('D3_05a', 3050.0, 1000.0, 490.0, 255, 600, 260),
    ('D3_05b', 3050.0, 1150.0, 490.0, 255, 600, 260),
    ('D3_05c', 3050.0, 1300.0, 490.0, 255, 600, 260),
    ('D3_05d', 3050.0, 1450.0, 490.0, 255, 600, 260),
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

    m = re.search(r'"_lightscaleHDR"\s+"([\d.]+)"', text)
    if not m:
        print('没找到 _lightscaleHDR')
        return 1
    old = m.group(1)
    text = text[:m.start(1)] + SCALE + text[m.end(1):]

    blocks = ''.join(
        TMPL.format(idnum=920001 + i, x=x, y=y, z=z, b=b, d=d, f=f)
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