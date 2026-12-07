# -*- coding: utf-8 -*-
"""R462：电梯可用性「NAV 证据闸门」——把 R460 的审计结果直接接到 R461 的移除动作上。

为什么要有这一步：
  R461 的判据是「顶层 z1 附近有没有静态可踏面」这个**生成期代理指标**，
  已被反例证伪——同一个井位的 wheat c2 在三份随机布局的 VMF 上命中数为 1 / 0 / 0，
  默认启用会误删一部真正可用的电梯（R461 因此把 `-DropUnusable` 默认关掉）。
  真正可信的证据只有一份：**已经生成好的 NAV**。有的话就是能用，没有就是不能用，
  和引擎 navgen 写进 console 的 `Floor 1 ('top') ... has no matching navigation areas`
  是同一套口径（nav_area.cpp 的 ConnectElevator 楼层匹配）。

本工具做的事：
  1. 读 VMF（字节级）+ NAV；
  2. 复用 r460 的 collect_elevators / audit_one 逐部电梯判 usable / unusable；
  3. 判 unusable 的电梯，按 r461 同口径整组收集待删实体块
     （func_elevator 本体 + parentname 子实体 + `<名字>_` 同前缀实体）；
  4. --apply 时按行区间从后往前删，输出新 VMF，并给出字节增量与前后 SHA256。

退出码（给 PowerShell 管线分叉用）：
  0 = 无需处理（没有电梯 / 全部 usable）；
  3 = 存在 unusable 但本次没带 --apply（只体检，供人工或管线决定下一步）；
  0 = 带 --apply 且已移除（结果写进报告 result=dropped）。

用法：
  python tool\\r462_nav_gate.py <map.vmf> --nav <map.nav> [--apply --out x.vmf] [--report r.json]
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import r458_elevator_fixer as fx          # 复用 VMF 实体/刷体解析（只读）
import r460_elevator_audit as audit       # 复用审计口径（extent ±128、z ±30）
from nav_parser import parse_nav


def sha256_bytes(data):
    """算字节级 SHA256，用于证明「判 keep 时输出与输入完全一致」。"""
    return hashlib.sha256(data).hexdigest().upper()


def pair_entities_with_elevators(ents, elevs):
    """把 r460 审计出来的电梯（只有坐标，没有实体引用）按 targetname 对回实体块。"""
    pairs = []
    for ev in elevs:
        name = ev['name']
        ent = None
        for e in ents:
            if e['classname'] != 'func_elevator':
                continue
            if (e['kv'].get('targetname') or e['kv'].get('id', 'elev')) == name:
                ent = e
                break
        pairs.append((ev, ent))
    return pairs


def collect_delete_ranges(ents, name):
    """收集一部电梯要整组删掉的所有实体块行区间（与 R461 的移除范围完全一致）。"""
    ranges = []
    for ent in ents:
        kv = ent['kv']
        cls = ent['classname']
        tn = kv.get('targetname', '') or ''
        pn = kv.get('parentname', '') or ''
        if cls == 'func_elevator' and tn == name:
            ranges.append(ent['range'])
        elif pn == name or tn.startswith(name + '_'):
            ranges.append(ent['range'])
    return ranges


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit('用法: python tool\\r462_nav_gate.py <map.vmf> --nav <map.nav> '
                         '[--apply --out x.vmf] [--report r.json]')
    vmf = Path(args[0])
    nav_path, out_path, report_path = None, None, None
    apply_ = '--apply' in args
    for i, a in enumerate(args):
        if a == '--nav' and i + 1 < len(args):
            nav_path = Path(args[i + 1])
        if a == '--out' and i + 1 < len(args):
            out_path = Path(args[i + 1])
        if a == '--report' and i + 1 < len(args):
            report_path = Path(args[i + 1])
    if nav_path is None:
        raise SystemExit('[R462] 必须用 --nav 指定已生成好的 NAV；没有 NAV 就没有证据，本工具不猜。')

    raw = vmf.read_bytes()
    lines = raw.decode('utf-8').split('\n')
    ents = fx.parse_entities(lines)

    rep = {
        'round': 'R462',
        'vmf': str(vmf),
        'nav': str(nav_path),
        'apply': apply_,
        'bytes_in': len(raw),
        'sha256_in': sha256_bytes(raw),
        'elevators': [],
    }

    elevs = audit.collect_elevators(vmf)
    if not elevs:
        # 没有电梯：原样通过，字节不动
        print('[R462] 本图没有 func_elevator，闸门直接放行')
        rep['result'] = 'no_elevator'
        rep['bytes_out'] = len(raw)
        rep['sha256_out'] = rep['sha256_in']
        if report_path:
            report_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding='utf-8')
        if apply_:
            Path(out_path or vmf).write_bytes(raw)
        return 0

    nav = parse_nav(nav_path)
    areas = nav['areas']
    print('[R462] %s：NAV %d 区，VMF 内 %d 部电梯' % (vmf.name, len(areas), len(elevs)))
    rep['nav_areas'] = len(areas)

    pairs = pair_entities_with_elevators(ents, elevs)
    del_ranges = []
    for ev, ent in pairs:
        r = audit.audit_one(ev, areas)
        f = r['floors']
        decision = 'drop' if r['verdict'] == 'unusable' else 'keep'
        item = {
            'name': r['name'],
            'center': r['center'],
            'z_bottom': r['z_bottom'],
            'z_top': r['z_top'],
            'bottom_matching': f['bottom']['matching'],
            'top_matching': f['top']['matching'],
            'nearest_if_miss': {k: f[k]['nearest_if_miss'] for k in ('bottom', 'top')
                                if f[k]['nearest_if_miss']},
            'verdict': r['verdict'],
            'decision': decision,
        }
        if decision == 'drop':
            if ent is None:
                # 审计到却对不回实体块属内部不一致，宁可报错也不乱删
                raise SystemExit('[R462] 内部错误：电梯 %s 找不到对应实体块' % r['name'])
            rs = collect_delete_ranges(ents, r['name'])
            item['entity_blocks'] = len(set(rs))
            del_ranges.extend(rs)
        rep['elevators'].append(item)
        print('[R462]   %s 中心(%.2f, %.2f) z %.1f..%.1f → bottom=%d top=%d = %s → %s'
              % (r['name'], ev['cx'], ev['cy'], r['z_bottom'], r['z_top'],
                 f['bottom']['matching'], f['top']['matching'], r['verdict'], decision))

    need_drop = any(e['decision'] == 'drop' for e in rep['elevators'])

    if not need_drop:
        # 全部可用：保持原字节（不做任何重写，保证 SHA 不变）
        print('[R462] 全部可用，闸门放行，VMF 字节零改动')
        rep['result'] = 'all_usable'
        rep['bytes_out'] = len(raw)
        rep['sha256_out'] = rep['sha256_in']
        if report_path:
            report_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding='utf-8')
            print('[R462] 报告 → %s' % report_path)
        if apply_:
            Path(out_path or vmf).write_bytes(raw)
        return 0

    if not apply_:
        # 只体检：不动盘，用退出码 3 告诉调用方「这里有不可用电梯，等你决定」
        print('[R462] 发现不可用电梯 %d 部，未带 --apply，只体检不写盘'
              % sum(1 for e in rep['elevators'] if e['decision'] == 'drop'))
        rep['result'] = 'has_unusable'
        rep['bytes_out'] = len(raw)
        rep['sha256_out'] = rep['sha256_in']
        if report_path:
            report_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding='utf-8')
            print('[R462] 报告 → %s' % report_path)
        return 3

    # 去重后按起点倒序删，前面行号不受影响（与 R461 同一手法）
    uniq = sorted(set(del_ranges), key=lambda r: r[0], reverse=True)
    for s, e in uniq:
        del lines[s:e + 1]
    new_raw = '\n'.join(lines).encode('utf-8')

    rep['removed_entity_blocks'] = len(uniq)
    rep['dropped'] = [e['name'] for e in rep['elevators'] if e['decision'] == 'drop']
    rep['bytes_out'] = len(new_raw)
    rep['sha256_out'] = sha256_bytes(new_raw)
    rep['result'] = 'dropped'

    out_path = Path(out_path or vmf)
    out_path.write_bytes(new_raw)
    print('[R462] 已移除 %d 个实体块（%s），写盘 %s：%d B（Δ%+d B）'
          % (len(uniq), '、'.join(rep['dropped']), out_path,
             len(new_raw), len(new_raw) - len(raw)))
    if report_path:
        report_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding='utf-8')
        print('[R462] 报告 → %s' % report_path)
    return 0


if __name__ == '__main__':
    sys.exit(main())
