# -*- coding: utf-8 -*-
"""直接给 BSP 的 entity lump 追加运行期实体，不重编地图。

用途：给城市/地铁/迷宫补 env_tonemap_controller（以及迷宫补 fog）。
好处：不跑 vbsp/vrad，不会丢 lightmap、cubemap、静态道具和已烘 nav。
用法：
  python add_runtime_env.py <bsp> [--tonemap min max rate percent] [--fog r g b start end]
默认只加 tonemap：1.0 2.5 0.25 5。
"""
import argparse
import shutil
from datetime import datetime
from pathlib import Path

from srctools.bsp import BSP
from srctools.vmf import Entity, Output


def add_tonemap(vmf, vmin, vmax, rate, percent):
    """追加 tonemap 控制器 + logic_auto，返回是否新增。"""
    for ent in vmf.entities:
        if ent['classname'] == 'env_tonemap_controller':
            print('  tonemap already present, skip')
            return False
    tm = Entity(vmf, {
        'classname': 'env_tonemap_controller',
        'targetname': 'map_tonemap',
        'spawnflags': '1',
        'origin': '0 0 512',
    })
    auto = Entity(vmf, {
        'classname': 'logic_auto',
        'origin': '0 0 512',
    }, outputs=[
        Output('OnMapSpawn', 'map_tonemap', 'SetAutoExposureMin', vmin, 0, times=-1),
        Output('OnMapSpawn', 'map_tonemap', 'SetAutoExposureMax', vmax, 0, times=-1),
        Output('OnMapSpawn', 'map_tonemap', 'SetTonemapRate', rate, 0, times=-1),
        Output('OnMapSpawn', 'map_tonemap', 'SetTonemapPercentBrightPixels', percent, 0, times=-1),
    ])
    vmf.entities.extend([tm, auto])
    print(f'  tonemap added: {vmin}/{vmax}/{rate}/{percent}')
    return True


def add_fog(vmf, r, g, b, start, end):
    """追加雾控制器；已有就跳过。"""
    for ent in vmf.entities:
        if ent['classname'] == 'env_fog_controller':
            print('  fog already present, skip')
            return False
    rgb = f'{r} {g} {b}'
    fog = Entity(vmf, {
        'classname': 'env_fog_controller',
        'fogenable': '1',
        # 【R438】fogenable2 / nearz 不是引擎解析的键，删除；起始距离用 fogstart。
        'fogcolor': rgb,
        'fogcolor2': rgb,
        'fogdir': '1 0 0',
        'fogstart': str(start),
        'fogend': str(end),
        'fogmaxdensity': '1',
        'farz': '16000',
        'origin': '0 0 512',
    })
    vmf.entities.append(fog)
    print(f'  fog added: {rgb} {start}~{end}')
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('bsp')
    ap.add_argument('--tonemap', nargs=4, metavar=('MIN', 'MAX', 'RATE', 'PCT'))
    ap.add_argument('--fog', nargs=5, metavar=('R', 'G', 'B', 'START', 'END'))
    ap.add_argument('--no-backup', action='store_true')
    args = ap.parse_args()

    path = Path(args.bsp)
    bsp = BSP(path)
    vmf = bsp.ents
    changed = False

    if args.tonemap:
        changed |= add_tonemap(vmf, *args.tonemap)
    if args.fog:
        changed |= add_fog(vmf, *args.fog)

    if not changed:
        print(f'NOP {path.name}')
        return 0

    if not args.no_backup:
        bak = path.with_suffix(path.suffix + '.bak-runtime-' + datetime.now().strftime('%Y%m%d-%H%M%S'))
        shutil.copy2(path, bak)
        print(f'  backup: {bak.name}')

    bsp.save(path)
    print(f'OK {path.name}: {path.stat().st_size} bytes')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
