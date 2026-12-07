#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
r471_quality_score.py —— 15 图「可玩性 / 丰富度 / 观感 / 性能」量化打分器（只读）

背景：
    R411 做过材质普查，R412 做过纸片化，R413/R414 做过浮空巡检，但「好玩不好玩」「丰不丰富」
    一直没有尺子。本工具把能直接从 VMF 里数出来的东西固化成 5 个维度，给出 15 图横排名次，
    让下一轮优化有靶子，而不是靠感觉。

5 个维度（全部可由 VMF 直接统计，不依赖进游戏）：
    D1 内容密度   : 道具（prop_static/physics/dynamic）总数 / 刷体(brushes) 数，以及模型种类数
    D2 玩法资源   : 武器刷新点 + 弹药 + 拾取物 + 升级点 的数量（决定路上有没有东西可捡）
    D3 空间结构   : 刷体数、trigger 数、func_brush 数（决定空间复杂度与互动面）
    D4 观感        : 光源数、材质种类数、Top5 材质占比（越低越分散 = 越不单调）
    D5 性能代理   : BSP 体积、面数（side 数）——越大越吃性能

打分方式：
    每个维度在 15 图里排 1..15 名，按 (15-rank)/14*100 折算成 0~100 的相对分；
    综合分 = 0.30*D1 + 0.30*D2 + 0.20*D3 + 0.10*D4 + 0.10*D5。
    注意：这是「相对尺子」，不是绝对美术标准；绝对值标准（亮度 140-170、过曝裁剪 ≤10%、
    Jaccard/孤儿材质等）已在 R412/R424 另行固化。

用法：
    python -X utf8 tool\r471_quality_score.py --out reports\r471_quality_score.json
"""

import argparse
import json
import os
import re
import sys
from collections import Counter

# ---------------------------- VMF 解析 ----------------------------

# 实体类名："class" "prop_static"
RE_CLASS = re.compile(r'"classname"\s+"([^"]+)"')
# 模型路径："model" "models/xxx.mdl"（只统计 prop_* 实体的模型多样性）
RE_MODEL = re.compile(r'"model"\s+"([^"]+)"')
# 材质路径："material" "BRICK/BRICKWALL..."
RE_MATERIAL = re.compile(r'"material"\s+"([^"]+)"')
# 刷体与面：VMF 里 solid / side 都是独立一行（带缩进）
RE_SOLID = re.compile(r'^\s*solid\s*$', re.M)
RE_SIDE = re.compile(r'^\s*side\s*$', re.M)

# 玩法资源相关的实体类（按前缀匹配）
PLAY_PREFIX = (
    'weapon_',          # 武器刷新
    'ammo_',            # 弹药
    'item_',            # 拾取物（药包/燃烧瓶等）
    'upgrade_',         # 升级点（激光/爆炸弹）
    'prop_dynamic',     # 会动的道具（门、机关）
    'func_button',      # 按钮
    'func_breakable',   # 可破坏物
)

# 观感相关的实体类
LIGHT_CLASSES = ('light', 'light_spot', 'light_environment', 'light_dynamic')


def scan_vmf(path):
    """扫描单个 VMF，返回原始计数（不做任何加权）"""
    with open(path, 'r', encoding='utf-8', errors='replace') as f:
        text = f.read()

    classes = Counter(RE_CLASS.findall(text))
    models = RE_MODEL.findall(text)
    materials = RE_MATERIAL.findall(text)

    brushes = len(RE_SOLID.findall(text))
    sides = len(RE_SIDE.findall(text))

    props = classes.get('prop_static', 0) + classes.get('prop_physics', 0) + classes.get('prop_dynamic', 0)
    plays = sum(v for k, v in classes.items() if k.startswith(PLAY_PREFIX))
    lights = sum(classes.get(c, 0) for c in LIGHT_CLASSES)

    mat_total = len(materials)
    mat_top5 = sum(c for _, c in Counter(materials).most_common(5))
    mat_distinct = len(set(materials))

    return {
        'brushes': brushes,
        'sides': sides,
        'props': props,
        'prop_models': len(set(models)),
        'plays': plays,
        'lights': lights,
        'materials': mat_distinct,
        'mat_total': mat_total,
        'mat_top5_ratio': (mat_top5 / mat_total) if mat_total else 0.0,
        'triggers': sum(v for k, v in classes.items() if k.startswith('trigger_')),
        'func_brush': classes.get('func_brush', 0),
        'entities': sum(classes.values()),
        'classes': dict(classes),
    }


def file_size(path):
    """取文件字节数；不存在返回 0"""
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


# ---------------------------- 相对打分 ----------------------------

def rank_score(values, higher_is_better=True):
    """把一组数值转成 0~100 的相对分（第 1 名 100 分，最后一名 0 分）"""
    n = len(values)
    if n <= 1:
        return [100.0] * n
    order = sorted(range(n), key=lambda i: values[i], reverse=higher_is_better)
    scores = [0.0] * n
    # 并列名次取相同分：按排序位置分配
    i = 0
    while i < n:
        j = i
        while j + 1 < n and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg_pos = (i + j) / 2.0
        s = (n - 1 - avg_pos) / (n - 1) * 100.0
        for k in range(i, j + 1):
            scores[order[k]] = s
        i = j + 1
    return scores


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=r'D:\L4D2_Work\ALL15_gen', help='15 图生成产物根目录')
    ap.add_argument('--out', default=r'reports\r471_quality_score.json', help='输出 JSON 路径')
    ap.add_argument('--md', default=r'reports\r471_quality_score.md', help='输出 Markdown 路径')
    args = ap.parse_args()

    # 现役 15 图的基名（与 addons 里 11 个 VPK 对应的最新一代）
    current = {
        'island':   ['all15_island_r429i_c1', 'all15_island_r429i_c2', 'all15_island_r429i_c3'],
        'wheat':    ['all15_wheat_r425w_c1', 'all15_wheat_r425w_c2', 'all15_wheat_r425w_c3'],
        'highrise': ['all15_highrise_r423h_c1', 'all15_highrise_r423h_c2', 'all15_highrise_r423h_c3'],
        'metro':    ['all15_metro_r426m_c1', 'all15_metro_r426m_c2', 'all15_metro_r426m_c3'],
        'maze':     ['all15_maze_r392full_c1', 'all15_maze_r392full_c2', 'all15_maze_r392full_c3'],
        'cruise':   ['all15_cruise_r354full_c1', 'all15_cruise_r354full_c2', 'all15_cruise_r354full_c3'],
        'skyisle':  ['all15_skyisle_r354full_c1', 'all15_skyisle_r354full_c2', 'all15_skyisle_r354full_c3'],
    }

    # 在 ALL15_gen 下递归找 VMF（同名可能散落在子目录）
    found = {}
    for dirpath, _dirnames, filenames in os.walk(args.root):
        for fn in filenames:
            if fn.lower().endswith('.vmf'):
                base = fn[:-4]
                found[base] = os.path.join(dirpath, fn)

    rows = []
    missing = []
    for mtype, names in current.items():
        for base in names:
            if base not in found:
                missing.append(base)
                continue
            vmf = found[base]
            st = scan_vmf(vmf)
            bsp = os.path.join(os.path.dirname(vmf), base + '.bsp')
            nav = os.path.join(os.path.dirname(vmf), base + '.nav')
            st['bsp_bytes'] = file_size(bsp)
            st['nav_bytes'] = file_size(nav)
            st['vmf_bytes'] = file_size(vmf)
            st['map'] = base
            st['type'] = mtype
            rows.append(st)

    if not rows:
        print('没有找到任何现役 VMF，检查 --root')
        return 2

    # 四个正向维度 + 一个反向维度（BSP 越大性能越差，故反向）
    d1 = [r['props'] / max(1, r['brushes']) * 100.0 for r in rows]          # 每 100 刷体挂几个道具
    d2 = [r['plays'] for r in rows]
    d3 = [r['brushes'] / 1000.0 for r in rows]                               # 千刷体数
    d4 = [(100.0 - r['mat_top5_ratio'] * 100.0) for r in rows]               # Top5 占比越低越好
    d5 = [-(r['bsp_bytes'] / 1e6) for r in rows]                             # BSP 越小越好

    s1 = rank_score(d1, True)
    s2 = rank_score(d2, True)
    s3 = rank_score(d3, True)
    s4 = rank_score(d4, True)
    s5 = rank_score(d5, True)  # d5 已取负，越大 = 越省，按正向排

    for i, r in enumerate(rows):
        r['score_density'] = round(s1[i], 1)
        r['score_play'] = round(s2[i], 1)
        r['score_structure'] = round(s3[i], 1)
        r['score_visual'] = round(s4[i], 1)
        r['score_perf'] = round(s5[i], 1)
        r['score_total'] = round(0.30 * s1[i] + 0.30 * s2[i] + 0.20 * s3[i] + 0.10 * s4[i] + 0.10 * s5[i], 1)

    # 最弱维度 = 15 图里得分最低的那一维（用于挑下一批次靶子）
    dims = [('内容密度', 'score_density'), ('玩法资源', 'score_play'), ('空间结构', 'score_structure'),
            ('观感', 'score_visual'), ('性能', 'score_perf')]
    weakest = {}
    for label, key in dims:
        vals = [r[key] for r in rows]
        weakest[label] = {'avg': round(sum(vals) / len(vals), 1), 'min': min(vals), 'min_map': rows[vals.index(min(vals))]['map']}

    rows.sort(key=lambda r: r['score_total'], reverse=True)
    for r in rows:
        r.pop('classes', None)  # 类字典太大，落盘只留计数

    payload = {
        'generated_at': __import__('datetime').datetime.now().astimezone().isoformat(timespec='seconds'),
        'root': args.root,
        'maps': rows,
        'missing': missing,
        'weakest_dimensions': weakest,
        'weights': {'density': 0.30, 'play': 0.30, 'structure': 0.20, 'visual': 0.10, 'perf': 0.10},
        'note': '相对尺子：名次分，不是绝对美术标准',
    }

    os.makedirs(os.path.dirname(args.out) or '.', exist_ok=True)
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    # Markdown 表
    lines = []
    lines.append('# R471 15 图质量评分（相对尺子）\n')
    lines.append('生成时间：%s ｜ 扫描根：`%s`\n' % (payload['generated_at'], args.root))
    lines.append('权重：内容密度 30 / 玩法资源 30 / 空间结构 20 / 观感 10 / 性能 10\n')
    lines.append('| 地图 | 类型 | 刷体 | 面数 | 道具 | 模型种 | 玩法点 | 光源 | 材质种 | Top5占比 | BSP(MB) | 综合 | 密度 | 玩法 | 结构 | 观感 | 性能 |')
    lines.append('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for r in rows:
        lines.append('| %s | %s | %d | %d | %d | %d | %d | %d | %d | %.1f%% | %.1f | **%.1f** | %.1f | %.1f | %.1f | %.1f | %.1f |' % (
            r['map'], r['type'], r['brushes'], r['sides'], r['props'], r['prop_models'], r['plays'],
            r['lights'], r['materials'], r['mat_top5_ratio'] * 100, r['bsp_bytes'] / 1e6,
            r['score_total'], r['score_density'], r['score_play'], r['score_structure'], r['score_visual'], r['score_perf']))
    lines.append('\n## 维度均值与最差图\n')
    lines.append('| 维度 | 均值分 | 最低分 | 最低图 |')
    lines.append('|---|---|---|---|')
    for label, info in weakest.items():
        lines.append('| %s | %.1f | %.1f | %s |' % (label, info['avg'], info['min'], info['min_map']))
    if missing:
        lines.append('\n缺失 VMF：%s' % ', '.join(missing))
    lines.append('\n> 说明：这是 15 图之间的相对排名分；绝对值标准（亮度 140–170、过曝裁剪 ≤10%、孤儿材质 ≤2%、TOOLS ≤35%）另见 R412/R424 记录。')
    with open(args.md, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')

    print('OK maps=%d missing=%d out=%s' % (len(rows), len(missing), args.out))
    print('\n'.join(lines[:6]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
