# -*- coding: utf-8 -*-
"""R460：电梯可用性审计工具 —— 用 NAV 证据判定一部 func_elevator 的上下两个停靠层
是否各自存在可站立的 nav 区。

判定口径（与引擎 nav_area.cpp:609–689 的 ConnectElevator 楼层匹配一致）：
  1. 2D：nav 区矩形与轿厢平台 footprint（中心 ±64u）有重叠；
  2. z：nav 区中心高度与停靠层高度差 ≤ 30u；
  3. **可用 = 上下两层各自至少命中 1 个 nav 区**（任一层为 0 即判不可用）。

为什么需要它：R454/R455 判 metro c2 与 wheat c3 电梯不可用时，靠的是人工把
navgen 日志、井位坐标、最近 nav 距离逐项对账；重新生成一张图又要重来一遍。
本工具把这件事自动化：喂 VMF + 已生成的 NAV，一次给出每部电梯的两层命中数与
「最近 nav 差多远」，可作为「生成器该不该造这部电梯」的客观依据。

用法：
  python tool\\r460_elevator_audit.py <map.vmf> <map.nav> [--json out.json]
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import r458_elevator_fixer as fx  # 复用 R458 固化器的 VMF 实体/刷体解析（只读，不写盘）
from nav_parser import parse_nav

Z_TOL = 30.0        # 楼层匹配容差（源码为 ±30u）
NEAR_REPORT = 400.0 # 未命中时，报告该层 400u 内最近的 nav，便于判断「差多远」


def collect_elevators(vmf_path):
    """从 VMF 里取每部电梯的平台包围盒与 top/bottom 高度。"""
    raw = Path(vmf_path).read_bytes()
    lines = raw.decode("utf-8").split("\n")
    ents = fx.parse_entities(lines)
    out = []
    for ent in ents:
        if ent['classname'] != 'func_elevator':
            continue
        kv = ent['kv']
        name = kv.get('targetname') or kv.get('id', 'elev')
        plat = None
        for sb in ent['solids']:
            b = sb['bbox']
            # 平台特征：水平 128×128、竖向 16（与 coord2map 的生成尺寸一致）
            if (abs((b[3] - b[0]) - 128) < 3 and abs((b[4] - b[1]) - 128) < 3
                    and abs((b[5] - b[2]) - 16) < 2):
                plat = sb
        if plat is None:
            # 退化情形：取水平面积最大的刷体，保证仍能给出判定而不是崩掉
            plat = max(ent['solids'], key=lambda s: fx.plane_area(s['bbox']))
        b = plat['bbox']
        z1 = float(kv.get('top', '').split()[-1]) if kv.get('top') else b[2] + 350.0
        # 引擎用的 extent 是 func_elevator 全部刷体的世界包围盒并集
        # （nav_mesh.cpp:538-547 调 CollisionProp()->WorldSpaceSurroundingBounds），
        # 即「平台 ±64」与「碰撞垫 ±128」的并集 = ±128；不能用轿厢 ±64 去判。
        ex0 = min(s['bbox'][0] for s in ent['solids'] if s['bbox'])
        ey0 = min(s['bbox'][1] for s in ent['solids'] if s['bbox'])
        ex1 = max(s['bbox'][3] for s in ent['solids'] if s['bbox'])
        ey1 = max(s['bbox'][4] for s in ent['solids'] if s['bbox'])
        out.append({
            'name': name,
            'cx': (b[0] + b[3]) / 2.0,
            'cy': (b[1] + b[4]) / 2.0,
            'x0': b[0], 'x1': b[3], 'y0': b[1], 'y1': b[4],
            'ext_x0': ex0, 'ext_x1': ex1, 'ext_y0': ey0, 'ext_y1': ey1,
            'z0': b[2], 'z1': z1,
        })
    return out


def audit_one(ev, areas):
    """对一部电梯做两层判定，返回审计字典。"""
    res = {'name': ev['name'], 'center': [ev['cx'], ev['cy']],
           'z_bottom': ev['z0'], 'z_top': ev['z1'], 'floors': {}}
    # 2D 重叠的候选区（与引擎 ConnectElevator 的第一步一致：用的是 extent ±128，不是轿厢 ±64）
    cand = []
    for a in areas:
        nw, se = a['nw'], a['se']
        if (nw[0] < ev['ext_x1'] and se[0] > ev['ext_x0']
                and nw[1] < ev['ext_y1'] and se[1] > ev['ext_y0']):
            cand.append(a)
    for label, z in (('bottom', ev['z0']), ('top', ev['z1'])):
        hits = [a for a in cand if abs(a['center'][2] - z) <= Z_TOL]
        near = None
        if not hits:
            # 没命中时给出「最近的 nav 差多远」：先按 2D 中心距离，再报 z 差
            best = None
            for a in areas:
                d2 = math.hypot(a['center'][0] - ev['cx'], a['center'][1] - ev['cy'])
                if d2 > NEAR_REPORT:
                    continue
                dz = abs(a['center'][2] - z)
                key = (dz, d2)
                if best is None or key < best[0]:
                    best = (key, a)
            if best:
                near = {'id': best[1]['id'], 'dz': round(best[0][0], 1),
                        'dist_xy': round(best[0][1], 1)}
        res['floors'][label] = {
            'z': z,
            'matching': len(hits),
            'ids': [a['id'] for a in hits][:8],
            'nearest_if_miss': near,
        }
    res['verdict'] = ('usable' if res['floors']['bottom']['matching'] > 0
                      and res['floors']['top']['matching'] > 0 else 'unusable')
    return res


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        raise SystemExit('用法: python tool\\r460_elevator_audit.py <map.vmf> <map.nav> [--json out.json]')
    vmf, navp = Path(args[0]), Path(args[1])
    out_json = None
    for i, a in enumerate(args):
        if a == '--json' and i + 1 < len(args):
            out_json = Path(args[i + 1])

    elevs = collect_elevators(vmf)
    if not elevs:
        print('[R460] 本图没有 func_elevator')
        rep = {'vmf': str(vmf), 'nav': str(navp), 'elevators': [], 'result': 'no_elevator'}
    else:
        nav = parse_nav(navp)
        areas = nav['areas']
        print('[R460] %s：nav %d 区' % (vmf.name, len(areas)))
        rep = {'vmf': str(vmf), 'nav': str(navp), 'nav_areas': len(areas), 'elevators': []}
        for ev in elevs:
            r = audit_one(ev, areas)
            rep['elevators'].append(r)
            f = r['floors']
            print('  %s 中心(%.2f, %.2f) z %.1f..%.1f → bottom=%d top=%d 判定=%s'
                  % (r['name'], ev['cx'], ev['cy'], ev['z0'], ev['z1'],
                     f['bottom']['matching'], f['top']['matching'], r['verdict']))
            for lab in ('bottom', 'top'):
                if f[lab]['matching'] == 0 and f[lab]['nearest_if_miss']:
                    n = f[lab]['nearest_if_miss']
                    print('    %s 未命中：最近 nav id=%s z 差 %.1f、水平 %.1f'
                          % (lab, n['id'], n['dz'], n['dist_xy']))
        rep['result'] = ('all_usable' if all(e['verdict'] == 'usable' for e in rep['elevators'])
                         else 'has_unusable')
    if out_json:
        out_json.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding='utf-8')
        print('[R460] 报告 → %s' % out_json)


if __name__ == '__main__':
    main()
