# -*- coding: utf-8 -*-
"""R561：把 r517_criteria.json 里「光照判据.材质红线_R560」的结论改成本轮实测的定案。

为什么改
--------
原条目写的处置是「删掉 $phong 五项」，但 pin24 实测证明删 phong 无效（整面仍 6.8~20.4）；
真正起作用的是 LightmappedGeneric 上加 $selfillum + 显式 $selfillummask（vgui/white），
因为 Source 在没有 $selfillummask 时用 basetexture 的 alpha 当遮罩，而 DXT5 贴图 alpha 全 0，
等于乘 0。这条必须在判据里改成定案，否则后面 15 张地图都会照错的方子施工。

用法
----
python fix_criteria_r561.py <json路径>
会先备份成 <原名>.bak_r561，再原地写回（保留键顺序）。
"""
import json
import shutil
import sys


def main():
    p = sys.argv[1]
    shutil.copyfile(p, p + '.bak_r561')
    with open(p, 'r', encoding='utf-8') as fh:
        d = json.load(fh)

    node = d['光照判据']['材质红线_R560']
    case = node['案例']
    case['处置'] = (
        '删 $phong 无效（pin24 实测 6.8~20.4）。定案做法：新建同 basetexture 的 '
        'LightmappedGeneric 材质（本项目为 coord2map/window_glass_lit），加 '
        '"$selfillum" "1" + "$selfillummask" "vgui/white" + "$selfillumtint" "[1.1 1.15 1.25]"；'
        '不给 $selfillummask 时 Source 用 basetexture 的 alpha 当遮罩，DXT5 贴图 alpha 全 0，自发光乘 0（pin23 因此更黑）。'
    )
    case['验证'] = (
        'pin25/pin26 七张 65.0 / 75.2 / 44.1 / 58.9 / 84.0 / 85.4 / 104.6 全部 ≥40；'
        'pin27（同材质 + UV 1.0→0.25 + lightmapscale 32→16）七张 44.91~107.42，整组 78.46'
    )
    node['状态'] = '已定案（R561 实拍确认）'
    node['_一句话'] = (
        'LightmappedGeneric 上做自发光必须显式给 $selfillummask（vgui/white），'
        '否则 basetexture 的 alpha=0 会把自发光乘成 0；删 $phong 不是解药'
    )

    with open(p, 'w', encoding='utf-8') as fh:
        json.dump(d, fh, ensure_ascii=False, indent='\t')
        fh.write('\n')
    print('已更新 %s（备份 %s.bak_r561）' % (p, p))
    print('处置：', case['处置'][:60], '...')
    print('状态：', node['状态'])
    return 0


if __name__ == '__main__':
    sys.exit(main())