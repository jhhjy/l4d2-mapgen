# -*- coding: utf-8 -*-
"""最小复现：单独把 S2_step 那块刷放进一张空 VMF 里编译，
看它是否同样触发 "no visible sides" 与世界包围盒 ±99999。
用于区分「刷块写法坏」还是「在地图上下文里被吃掉」。
"""
import os, subprocess

GAME = r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
OUT = r'D:\L4D2_Work\_r517\_runs\r521_nav\min_repro.vmf'

# 直接手写一个盒体：坐标与 S2_step 同尺寸，放在原点附近
BOX = ('-100 0 0', '-88 0 0', '-88 25 0', '-100 25 0', '-100 0 147', '-88 25 147')

TPL = '''versioninfo
{{
	"editorversion" "400"
	"editorbuild" "8860"
	"mapversion" "1"
	"formatversion" "100"
	"prefab" "0"
}}
visgroups
{{
}}
viewsettings
{{
	"bSnapToGrid" "1"
	"bShowGrid" "1"
	"bShowLogicalGrid" "0"
	"nGridSpacing" "64"
	"bShow3DGrid" "0"
}}
world
{{
	"id" "1"
	"classname" "worldspawn"
	"mapversion" "1"
	"skyname" "sky_l4d_night02_hdr"
{solids}
}}
entity
{{
	"id" "900"
	"classname" "info_player_start"
	"origin" "-94 12 40"
}}
'''

# 六面盒：按「外法线朝外」的三角形点序生成（与 vbsp 约定一致）
def solid_block(bid, sid, mn, mx):
    x0, y0, z0 = mn
    x1, y1, z1 = mx
    # 每面三个点，顺序保证 cross(p1-p0, p2-p0) 指外
    faces = [
        ('concrete/concrete_floor_01', [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1)]),  # +Z 顶
        ('TOOLS/TOOLSNODRAW', [(x0, y1, z0), (x1, y1, z0), (x0, y0, z0)]),          # -Z 底
        ('concrete/concrete_floor_01', [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1)]),  # -X
        ('concrete/concrete_floor_01', [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1)]),  # +X
        ('concrete/concrete_floor_01', [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1)]),  # -Y
        ('concrete/concrete_floor_01', [(x0, y1, z0), (x1, y1, z1), (x1, y1, z0)]),  # +Y
    ]
    out = ['\tsolid\n\t{', '\t\t"id" "%d"' % bid]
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
    body = solid_block(10, 11, (-500, -500, 0), (500, 500, 200))  # 一块垫底，便于有实体
    body += '\n' + solid_block(20, 21, (-100, 0, 200), (-88, 25, 347))  # 目标尺寸刷
    text = TPL.format(solids=body)
    open(OUT, 'w', encoding='utf-8').write(text)
    print('写出', OUT)
    r = subprocess.run([os.path.join(GAME, 'bin', 'vbsp.exe'), '-game', GAME, OUT],
                       capture_output=True, text=True, errors='replace')
    lines = [l for l in r.stdout.splitlines() if 'no visible' in l or 'Too many' in l]
    print('rc=', r.returncode, '刷告警:', lines[:4])


if __name__ == '__main__':
    main()
