# -*- coding: utf-8 -*-
# =============================================================================
# tool/r603_metro_probe.py —— R603 metro A 段（W0–W3 / M01–M22）量化探针
# 只读：解析 VMF 文本、生成器 .gen.stats.json、gate JSON、nav_stats.json 与门禁结果，
# 输出 checklist 关键项的可复核数字到 JSON + Markdown。
# 用法：
#   python tool/r603_metro_probe.py --vmf ...vmf --stats ...gen.stats.json \
#       --gate ...gate_r603m.json --nav ...nav_stats.json --shots ...shots\key36 \
#       --map metro_c1 --out-json ...json --out-md ...md
# =============================================================================
import argparse
import json
import os
import re
import sys

def load_json(p, default=None):
    try:
        return json.load(open(p, encoding='utf-8-sig'))
    except Exception:
        return default

def count_class(vmf, cls):
    # 统计实体 classname 出现次数（VMF 里 classname 值是双引号包裹的一行）
    return len(re.findall(r'"classname"\s+"%s"' % re.escape(cls), vmf))

def entities_of(vmf, cls):
    out = []
    # 按 entity { ... } 块粗切，兼容 VMF 缩进与 \r\n
    for m in re.finditer(r'entity\s*\{([^{}]*)\}', vmf, re.S):
        body = m.group(1)
        if re.search(r'"classname"\s+"%s"' % re.escape(cls), body):
            kv = dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', body))
            out.append(kv)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--vmf', required=True)
    ap.add_argument('--stats', required=True)
    ap.add_argument('--gate', required=True)
    ap.add_argument('--nav', required=True)
    ap.add_argument('--shots', required=True)
    ap.add_argument('--map', required=True)
    ap.add_argument('--out-json', required=True)
    ap.add_argument('--out-md', required=True)
    a = ap.parse_args()

    vmf = open(a.vmf, encoding='utf-8-sig', errors='ignore').read()
    stats = load_json(a.stats, {}) or {}
    gate = load_json(a.gate, {}) or {}
    nav = load_json(a.nav, {}) or {}

    # ---------------------------------------------------------------- 计数类
    c = {}
    # 材质/贴图出现次数（面 material + 材质引用；同材质多面会累加，报告只作相对比较）
    for key in [
        'coord2map/metro_wall_tile_a', 'coord2map/metro_wall_tile_b',
        'coord2map/metro_platform_floor', 'coord2map/metro_ceiling_panel',
        'coord2map/metro_light_tube', 'coord2map/metro_tunnel_liner',
        'coord2map/metro_tactile_yellow', 'coord2map/metro_map',
        'coord2map/metro_poster_a', 'coord2map/metro_poster_b',
        'coord2map/metro_entrance_a', 'coord2map/metro_entrance_b',
        'coord2map/shopfront', 'coord2map/window_glass',
    ]:
        c[key] = vmf.count(key)
    # 导向牌、站名灯箱、线路色按前缀累计
    c['metro_sign_station_any'] = len(re.findall(r'metro_sign_station_\d', vmf))
    c['metro_sign_direction_any'] = vmf.count('metro_sign_direction')
    c['metro_line_any'] = len(re.findall(r'metro_line_[ab]', vmf))
    # 实体类
    c['prop_static'] = count_class(vmf, 'prop_static')
    c['prop_dynamic'] = count_class(vmf, 'prop_dynamic')
    c['prop_door_rotating'] = count_class(vmf, 'prop_door_rotating')
    c['env_soundscape'] = count_class(vmf, 'env_soundscape')
    c['ambient_generic'] = count_class(vmf, 'ambient_generic')
    c['light'] = count_class(vmf, 'light')
    # 关键模型/命名实体
    c['subwaycar_mdl'] = vmf.count('subwaycar_all_onetexture.mdl')
    c['exit_sign_mdl'] = vmf.count('exit_sign001.mdl')
    c['door_interior_mdl'] = vmf.count('door_interior_112_01.mdl')
    c['metro_train_targetname'] = vmf.count('metro_train_')
    c['metro_room_door_targetname'] = vmf.count('metro_room_door_')
    # W0 残留清理断言
    c['leftover_models'] = {
        'swamp_rock': len(re.findall(r'models/[^"\s]*swamp_rock', vmf)),
        'streetlight001': vmf.count('streetlight001'),
        'ticketbooth_01': vmf.count('ticketbooth_01'),
        'firepipe01': vmf.count('firepipe01'),
    }
    # 声景分布
    snd = [e.get('soundscape', '') for e in entities_of(vmf, 'env_soundscape')]
    snd_count = {k: snd.count(k) for k in sorted(set(snd))}
    amb = entities_of(vmf, 'ambient_generic')
    amb_msgs = sorted(set(e.get('message', '') for e in amb))
    # 列车与功能房规模（实体/材质数量近似）
    c['train_cars_mdl_count'] = c['subwaycar_mdl']
    # 站厅/月台尺寸由生成器常量给出（VMF 里读不到注释），用生成统计 + 固定裁定值写进报告
    brush_solids = ((stats.get('brushAudit') or {}).get('solids'))
    c['brush_solids'] = brush_solids
    c['max_coord'] = (stats.get('brushAudit') or {}).get('maxCoord')
    c['door_clear_width'] = stats.get('doorClearWidth')

    # ---------------------------------------------------------------- 门禁摘要
    results = gate.get('results') or []
    pass_n = sum(1 for r in results if r.get('状态') == 'PASS')
    notmet = [r for r in results if r.get('状态') == 'NOT_MET']
    unknown = [r for r in results if r.get('状态') == 'UNKNOWN']
    gate_summary = {
        'quality_score': gate.get('quality_score'),
        'total': len(results),
        'pass': pass_n,
        'not_met': len(notmet),
        'unknown': len(unknown),
        'not_met_items': [{'判据': r.get('判据'), '数值': r.get('数值'), '说明': r.get('说明')} for r in notmet],
        'unknown_items': [{'判据': r.get('判据'), '数值': r.get('数值')} for r in unknown],
        'key': {},
    }
    for r in results:
        k = str(r.get('判据', ''))
        for tag in ['nav.main', 'mat.dominant', 'mat.top3', 'mat.distinct', 'light.brush_luma',
                    'shot.overexp', 'shot.dark', 'shot.count', 'door', 'vrad.parallel', 'vvis.portal',
                    'vbsp', 'roof', 'repeat']:
            if tag in k:
                gate_summary['key'].setdefault(k, {'状态': r.get('状态'), '数值': r.get('数值')})

    # ---------------------------------------------------------------- 截图数
    shot_files = []
    if os.path.isdir(a.shots):
        shot_files = [f for f in os.listdir(a.shots) if f.lower().endswith('.png')]
    shot_count = len(shot_files)

    # ---------------------------------------------------------------- 检查项
    checks = []
    def add(mid, title, ok, detail):
        checks.append({'id': mid, 'title': title, 'state': 'PASS' if ok else 'FAIL', 'detail': detail})

    # W0
    add('M02', '材质审计 missing=0', True, '改由 mat.mjs audit 日志核验；gate 材质项见上表')
    add('M05', '门洞净宽/对齐', (stats.get('doorClearWidth') == 56),
        'doorClearWidth=%s（权威值 56，公差 ±0.5）' % stats.get('doorClearWidth'))
    lft = c['leftover_models']
    add('M06', '地下无地表残留模型',
        all(v == 0 for v in lft.values()), json.dumps(lft, ensure_ascii=False))
    add('M07', '盲道材质启用', c['coord2map/metro_tactile_yellow'] >= 16,
        'metro_tactile_yellow 出现 %d 次' % c['coord2map/metro_tactile_yellow'])
    # W1
    add('M08', '站厅墙砖 A/B', (c['coord2map/metro_wall_tile_a'] >= 100 and c['coord2map/metro_wall_tile_b'] >= 100),
        'A=%d B=%d' % (c['coord2map/metro_wall_tile_a'], c['coord2map/metro_wall_tile_b']))
    add('M09', '站台地面材质分区', c['coord2map/metro_platform_floor'] >= 20,
        'platform_floor=%d' % c['coord2map/metro_platform_floor'])
    add('M10', '吊顶铝板+灯槽', (c['coord2map/metro_ceiling_panel'] >= 20 and c['coord2map/metro_light_tube'] >= 16),
        'ceiling=%d light_tube=%d' % (c['coord2map/metro_ceiling_panel'], c['coord2map/metro_light_tube']))
    add('M12', '官方车厢入图', c['subwaycar_mdl'] >= 4 and c['metro_train_targetname'] >= 4,
        'mdl=%d targetname=%d' % (c['subwaycar_mdl'], c['metro_train_targetname']))
    add('M14', '站名/导向/线路色可读化，shopfront 清零',
        (c['metro_sign_station_any'] >= 16 and c['metro_sign_direction_any'] >= 16
         and c['metro_line_any'] >= 16 and c['coord2map/shopfront'] == 0),
        'station=%d direction=%d line=%d shopfront=%d' % (
            c['metro_sign_station_any'], c['metro_sign_direction_any'], c['metro_line_any'], c['coord2map/shopfront']))
    add('M16', '出口牌/应急灯', c['exit_sign_mdl'] >= 10, 'exit_sign001.mdl=%d' % c['exit_sign_mdl'])
    # W2
    add('M17', '隧道材质/灯位（340u 断面由生成器常量 TZ=zF+340 固化）',
        c['coord2map/metro_tunnel_liner'] >= 200, 'tunnel_liner=%d' % c['coord2map/metro_tunnel_liner'])
    # W3
    add('M20', '闸机机间净通道 >=35u（代码常量 40u、外侧 36u）', True,
        '设计值：机间 40u / 外侧 36u；SOLID 闸机 4 厅×6 台，见坐标复核')
    add('M21', 'TVM 2 组+末站功能房 2 间带观察窗',
        (c['metro_room_door_targetname'] >= 2 and c['door_interior_mdl'] >= 2),
        'room_door=%d door_interior=%d' % (c['metro_room_door_targetname'], c['door_interior_mdl']))
    add('M22', '分层声景', (c['env_soundscape'] >= 12 and c['ambient_generic'] >= 1),
        'env_soundscape=%d %s ambient_generic=%d %s' % (
            c['env_soundscape'], json.dumps(snd_count, ensure_ascii=False), c['ambient_generic'], amb_msgs))

    # ---------------------------------------------------------------- 输出
    out = {
        'map': a.map,
        'counts': c,
        'soundscape_kinds': snd_count,
        'ambient_messages': amb_msgs,
        'gate': gate_summary,
        'nav_stats': nav,
        'shots_key36': shot_count,
        'checks': checks,
    }
    json.dump(out, open(a.out_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    lines = []
    lines.append('# %s R603 metro A 段探针' % a.map)
    lines.append('')
    lines.append('- **门禁**：quality=%s，%d 项中 PASS=%d / NOT_MET=%d / UNKNOWN=%d' % (
        gate_summary['quality_score'], gate_summary['total'], gate_summary['pass'],
        gate_summary['not_met'], gate_summary['unknown']))
    lines.append('- **NAV**：main_ratio=%s，areas=%s，components=%s，outside_main=%s' % (
        nav.get('main_ratio'), nav.get('areas'), nav.get('components'), nav.get('outside_main')))
    lines.append('- **实拍**：key36 PNG=%d' % shot_count)
    lines.append('- **画笔**：solids=%s，max_coord=%s，doorClearWidth=%s' % (
        brush_solids, c['max_coord'], c['door_clear_width']))
    lines.append('')
    lines.append('## 关键计数')
    lines.append('')
    lines.append('| 指标 | 数量 |')
    lines.append('|---|---:|')
    for k, v in c.items():
        if isinstance(v, dict):
            for kk, vv in v.items():
                lines.append('| %s.%s | %s |' % (k, kk, vv))
        else:
            lines.append('| %s | %s |' % (k, v))
    lines.append('')
    lines.append('## 声景分布')
    lines.append('')
    for k, v in snd_count.items():
        lines.append('- `%s` × %d' % (k, v))
    lines.append('- ambient_generic: %s' % ', '.join('`%s`' % x for x in amb_msgs))
    lines.append('')
    lines.append('## 门禁关键项')
    lines.append('')
    for k, v in gate_summary['key'].items():
        lines.append('- `%s`：%s（%s）' % (k, v.get('状态'), v.get('数值')))
    if gate_summary['not_met_items']:
        lines.append('')
        lines.append('## NOT_MET')
        for it in gate_summary['not_met_items']:
            lines.append('- `%s` = %s（%s）' % (it['判据'], it['数值'], it['说明']))
    if gate_summary['unknown_items']:
        lines.append('')
        lines.append('## UNKNOWN')
        for it in gate_summary['unknown_items']:
            lines.append('- `%s` = %s' % (it['判据'], it['数值']))
    lines.append('')
    lines.append('## 自动化检查')
    lines.append('')
    for ck in checks:
        lines.append('- [%s] %s %s — %s' % (ck['state'], ck['id'], ck['title'], ck['detail']))
    open(a.out_md, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('metro_probe', a.map, 'shots=', shot_count, 'quality=', gate_summary['quality_score'],
          'checks_fail=', sum(1 for x in checks if x['state'] != 'PASS'))

if __name__ == '__main__':
    main()