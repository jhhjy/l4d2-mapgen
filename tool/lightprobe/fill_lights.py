# -*- coding: utf-8 -*-
"""R561：三个"深阴影机位"补 1 盏漫射补光（pin28）。

为什么是这三台
--------------
216 全量里只有 3 张单帧 mean < 40，全部落在这三台机位上：
    D2_03 前  26.70   院子墙角，整面 facade_concrete 处在阴影里
    D4_05 下  35.80   大空场柏油俯视
    D6_02 下  36.71   大空场柏油俯视
它们都不是"漏光"问题：前两个是画面里没有受光面（或全是深色柏油），
靠再抬整体环境光只能 +3~5，抬不到 40。所以按机位各补一盏"漫射补光"。

摆法
----
灯放在机位正上方 240u、机位水平位置上——这个点在 navmesh 空腔里，
保证不会插进墙里；离机位近，等于一块"反射板"的柔和正面填充，
不会在墙上留下明显光斑。

数量纪律
--------
R560 定下的"补光灯总数 ≤80 盏"仍然守：现有 71 盏 + 这 3 盏 = 74 盏。

用法
----
python fill_lights.py <输入vmf> <输出vmf>
"""
import sys

# (标签, x, y, 灯高 z)  —— z = 机位 z - 64（取 nav 面中心）+ 304，即地面以上 240
FILLS = [
    ('D2_03', -2950.0, 875.0, 334.0 - 64.0 + 240.0),
    ('D4_05', 3937.5, -4700.0, 368.7 - 64.0 + 240.0),
    ('D6_02', 4450.0, -3937.5, 394.4 - 64.0 + 240.0),
]

LIGHT_TMPL = '''entity
{{
	"id" "{idnum}"
	"classname" "light"
	"origin" "{x:.1f} {y:.1f} {z:.1f}"
	"_light" "235 224 205 150"
	"_lightHDR" "235 224 205 150"
	"_distance" "900"
	"_fifty_percent_distance" "420"
	"spawnflags" "0"
}}
'''


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    src, dst = sys.argv[1], sys.argv[2]
    text = open(src, 'rb').read().decode('latin-1')

    # id 从一个很大的数起，避免和地图内已有 id 撞
    base = 900001
    blocks = ''.join(
        LIGHT_TMPL.format(idnum=base + i, x=x, y=y, z=z)
        for i, (_, x, y, z) in enumerate(FILLS))

    # 【R560 教训】追加到文件末尾，不要插到最后一个 '}' 之前
    out = text.rstrip() + '\n\n' + blocks
    open(dst, 'wb').write(out.encode('latin-1'))

    print('写入 %s' % dst)
    print('新增补光 %d 盏：' % len(FILLS))
    for tag, x, y, z in FILLS:
        print('   %-6s (%.1f, %.1f, %.1f)' % (tag, x, y, z))
    print('字节数 %d' % len(out.encode('latin-1')))
    return 0


if __name__ == '__main__':
    sys.exit(main())