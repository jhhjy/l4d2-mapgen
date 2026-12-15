# -*- coding: utf-8 -*-
"""
R560：往两条"玻璃窄巷"里按巷道轴线补灯（pin26）。

为什么写
--------
D2_08 / D3_05 两台机位所在的是宽 200~320u 的玻璃夹道，实拍 6.8~31。
之前 pin13 的 453 盏、pin15 的 10 盏玻璃正面灯都无效，原因是那些灯
是按"离墙 180u 往外推"生成的——巷子只有 200~300u 宽，180u 已经推进
对面楼里了，被 brush 挡住，只能给出 +5 的漏光。

这一版改成"沿巷道轴线、离地 70u、间距 150u"摆灯，保证灯在空腔里。

用法
----
python alley_lamps.py <输入vmf> <输出vmf>
"""
import re
import sys

# 两条巷子的轴线（都由 R560 的射线实测确定）
# D2_08 机位 (1812.5, 75.0, 502.0)：-y 98.2u / +y 619.4u → 沿 y 走
# D3_05 机位 (3050.0, 1150.0, 484.0)：-y 179.8u / +y 831.0u → 沿 y 走
LANES = [
    # (名字, 固定 x, y 起, y 止, 步长, 灯高 z)
    ('D2_08', 1812.5, -20.0, 560.0, 150.0, 508.0),
    ('D3_05', 3050.0, 1000.0, 1560.0, 150.0, 490.0),
]

LIGHT_TMPL = '''entity
{{
	"classname" "light"
	"origin" "{x:.1f} {y:.1f} {z:.1f}"
	"_light" "255 240 220 420"
	"_lightHDR" "255 240 220 420"
	"_distance" "600"
	"_fifty_percent_distance" "260"
	"spawnflags" "0"
}}
'''


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    src, dst = sys.argv[1], sys.argv[2]
    text = open(src, 'rb').read().decode('latin-1')

    made = []
    for name, x, y0, y1, step, z in LANES:
        y = y0
        while y <= y1:
            made.append((name, x, y, z))
            y += step

    blocks = ''.join(LIGHT_TMPL.format(x=x, y=y, z=z) for _, x, y, z in made)

    # 直接追加到文件末尾。
    # 【R560 教训】不能插到最后一个 '}' 之前：这份 VMF 的末尾是最后一个 light 实体，
    # 最后那个 '}' 是"那盏灯"的收尾，插进去会变成灯内部键，实体不生效、bsp 大小不变。
    out = text.rstrip() + '\n\n' + blocks
    open(dst, 'wb').write(out.encode('latin-1'))

    print('写入 %s' % dst)
    print('新增灯 %d 盏：' % len(made))
    for name, x, y, z in made:
        print('   %-6s (%.1f, %.1f, %.1f)' % (name, x, y, z))
    return 0


if __name__ == '__main__':
    sys.exit(main())