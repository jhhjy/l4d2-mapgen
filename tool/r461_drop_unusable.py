# -*- coding: utf-8 -*-
"""R461：不可用电梯整组移除（生成器后置步骤）。

判据（R460 的代理指标）：排除电梯自有/子实体后，顶层 z1 附近（z∈[z1-6, z1+20]）
在 extent ±128 范围内**没有任何静态刷体的顶面** → 判「顶层是空气」，整组移除。

为什么：coord2map 只要楼梯井 ≥512×512 就会造电梯，不看顶层有没有真实楼层。
wheat c3 的装饰塔电梯（z 256..1038）就是这样产生的：R455 实测 navgen 13 行
`Floor 1 ('top') has no matching navigation areas`，人工删了 12 个实体。
本脚本把那次数小时的人工判断固化成一步。

移除范围（与 R454/R455 手工删除同口径）：
  1. `func_elevator` 本体；
  2. 其子实体（`parentname` = 电梯名：护栏 func_brush、trigger_push）；
  3. 同前缀实体（`targetname` 以 `<电梯名>_` 开头：按钮、logic_relay、已有竖井壁）。

用法：
  python tool\\r461_drop_unusable.py <map.vmf> --apply [--out x.vmf] [--report r.json]
  不带 --apply 只判定不写盘。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import r458_elevator_fixer as fx  # 复用 VMF 解析（只读）

Z_LO, Z_HI = -6.0, 20.0   # 顶层可踏面的顶面容差（与 R460 探针一致）
EXT = 128.0               # 引擎 extent 半径（平台 ±64 与碰撞垫 ±128 的并集）


def own_ids(ents, ev):
    """电梯自有刷体的对象 id 集合（本体 + 子实体 + 同前缀实体）。"""
    own = {id(s) for s in ev['solids']}
    for ent in ents:
        kv = ent['kv']
        if kv.get('parentname') == ev['name'] or kv.get('targetname', '').startswith(ev['name'] + '_'):
            for s2 in ent['solids']:
                own.add(id(s2))
    return own


def top_floor_hits(statics, cx, cy, z1):
    """顶层静态可踏面计数：顶面 z 落在 [z1-6, z1+20] 且 XY 与 ±128 盒相交。"""
    hits = []
    for sb in statics:
        b = sb['bbox']
        if not b:
            continue
        if b[5] < z1 + Z_LO or b[5] > z1 + Z_HI:
            continue
        if b[0] >= cx + EXT or b[3] <= cx - EXT or b[1] >= cy + EXT or b[4] <= cy - EXT:
            continue
        hits.append(sb)
    return hits


def collect(ents):
    """取每部电梯的平台中心/z0/z1（与 fixer 同口径）。"""
    out = []
    for ent in ents:
        if ent['classname'] != 'func_elevator':
            continue
        kv = ent['kv']
        name = kv.get('targetname') or kv.get('id', 'elev')
        plat = None
        for sb in ent['solids']:
            b = sb['bbox']
            if not b:
                continue
            if (abs((b[3] - b[0]) - 128) < 3 and abs((b[4] - b[1]) - 128) < 3
                    and abs((b[5] - b[2]) - 16) < 2):
                plat = sb
        if plat is None:
            plat = max(ent['solids'], key=lambda s: fx.plane_area(s['bbox']))
        b = plat['bbox']
        z1 = float(kv.get('top', '').split()[-1]) if kv.get('top') else b[2] + 350.0
        out.append({'name': name, 'ent': ent, 'solids': ent['solids'],
                    'cx': (b[0] + b[3]) / 2.0,
                    'cy': (b[1] + b[4]) / 2.0, 'z0': b[2], 'z1': z1})
    return out


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit('用法: python tool\\r461_drop_unusable.py <map.vmf> --apply [--out x.vmf] [--report r.json]')
    vmf = Path(args[0])
    apply_ = '--apply' in args
    out_path, report_path = vmf, None
    for i, a in enumerate(args):
        if a == '--out' and i + 1 < len(args):
            out_path = Path(args[i + 1])
        if a == '--report' and i + 1 < len(args):
            report_path = Path(args[i + 1])

    raw = vmf.read_bytes()
    lines = raw.decode('utf-8').split('\n')
    ents = fx.parse_entities(lines)
    all_solids = [s for ent in ents for s in ent['solids']]
    elevs = collect(ents)
    rep = {'vmf': str(vmf), 'bytes_in': len(raw), 'apply': apply_, 'elevators': [], 'dropped': []}

    if not elevs:
        print('[R461] 本图没有 func_elevator，无需处理')
        rep['result'] = 'no_elevator'
        rep['bytes_out'] = len(raw)
        if report_path:
            report_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding='utf-8')
        if apply_:
            out_path.write_bytes(raw)
        return

    del_ranges = []
    for ev in elevs:
        own = own_ids(ents, ev)
        statics = [s for s in all_solids if id(s) not in own]
        hits = top_floor_hits(statics, ev['cx'], ev['cy'], ev['z1'])
        item = {'name': ev['name'], 'cx': ev['cx'], 'cy': ev['cy'],
                'z0': ev['z0'], 'z1': ev['z1'], 'top_floor_hits': len(hits),
                'verdict': 'keep' if hits else 'drop'}
        rep['elevators'].append(item)
        print('[R461] %s z %.1f..%.1f 顶层可踏面 %d → %s' % (
            ev['name'], ev['z0'], ev['z1'], len(hits), item['verdict']))
        if hits:
            continue
        rep['dropped'].append(ev['name'])
        # 收集要删的实体块
        for ent in ents:
            kv = ent['kv']
            if ent['classname'] == 'func_elevator' and kv.get('targetname') == ev['name']:
                del_ranges.append(ent['range'])
            elif kv.get('parentname') == ev['name'] or kv.get('targetname', '').startswith(ev['name'] + '_'):
                del_ranges.append(ent['range'])

    if del_ranges:
        # 去重、按起点倒序删除（从后往前删，前面行号不受影响）
        uniq = sorted(set(del_ranges), key=lambda r: r[0], reverse=True)
        for s, e in uniq:
            del lines[s:e + 1]
        rep['removed_entity_blocks'] = len(uniq)
        print('[R461] 已移除 %d 个实体块（%s）' % (len(uniq), '、'.join(rep['dropped'])))

    new_raw = '\n'.join(lines).encode('utf-8')
    rep['bytes_out'] = len(new_raw)
    rep['result'] = 'dropped' if rep['dropped'] else 'all_keep'
    if report_path:
        report_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding='utf-8')
        print('[R461] 报告 → %s' % report_path)
    if apply_:
        out_path.write_bytes(new_raw)
        print('[R461] 写盘 %s：%d B（Δ%+d B）' % (out_path, len(new_raw), len(new_raw) - len(raw)))


if __name__ == '__main__':
    main()
