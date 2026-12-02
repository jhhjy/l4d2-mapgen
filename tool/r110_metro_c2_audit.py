#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R110 metro_c2 只读审计：天花材质/灯光/重复 brush。
不修改 VMF/BSP，只输出 JSON 和终端摘要。"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "metro_c2.vmf"
OUT = ROOT / "reports" / "r110_metro_c2_audit.json"

TOKEN_RE = re.compile(r'"([^"]*)"|([{}])|([^\s{}"]+)')


def parse_vmf(text: str):
    """把 VMF 的 KeyValues 转成节点树；节点保存 props 与子节点。"""
    tokens = []
    for m in TOKEN_RE.finditer(text):
        if m.group(2) is not None:
            tokens.append(('brace', m.group(2)))
        elif m.group(1) is not None:
            tokens.append(('str', m.group(1)))
        elif m.group(3) is not None:
            # VMF 根块名（versioninfo/world/entity/solid/side）通常不加引号。
            tokens.append(('bare', m.group(3)))
    pos = 0

    def parse_block(stop_at_brace=False):
        nonlocal pos
        node = {'props': defaultdict(list), 'children': []}
        while pos < len(tokens):
            typ, val = tokens[pos]
            if typ == 'brace' and val == '}':
                pos += 1
                if stop_at_brace:
                    return node
                continue
            if typ == 'brace' and val == '{':
                pos += 1
                child = parse_block(True)
                node['children'].append(child)
                continue
            if typ not in {'str', 'bare'}:
                pos += 1
                continue
            key = val
            pos += 1
            if pos >= len(tokens):
                break
            typ2, val2 = tokens[pos]
            if typ2 == 'brace' and val2 == '{':
                pos += 1
                child = parse_block(True)
                child['name'] = key
                node['children'].append(child)
                continue
            if typ2 in {'str', 'bare'}:
                node['props'][key].append(val2)
                pos += 1
                continue
            pos += 1
        return node

    root = parse_block(False)
    return root


def get_prop(node, key, default=''):
    vals = node.get('props', {}).get(key)
    return vals[-1] if vals else default


def points_from_plane(plane: str):
    """plane 形如 (x y z) (x y z) (x y z)，返回三个点。"""
    return [tuple(float(v) for v in m) for m in re.findall(r'\(\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\)', plane)]


def nodes_by_name(node, name):
    if node.get('name') == name:
        yield node
    for c in node.get('children', []):
        yield from nodes_by_name(c, name)


def collect_solids(node):
    for s in nodes_by_name(node, 'solid'):
        sides = list(nodes_by_name(s, 'side'))
        if sides:
            yield s, sides


def brush_face_planes(sides):
    planes = []
    for side in sides:
        p = get_prop(side, 'plane')
        pts = points_from_plane(p)
        if len(pts) == 3:
            planes.append((pts, get_prop(side, 'material')))
    return planes


def bbox_from_points(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    return (round(min(xs), 1), round(min(ys), 1), round(min(zs), 1),
            round(max(xs), 1), round(max(ys), 1), round(max(zs), 1))


def main():
    text = VMF.read_text(encoding='utf-8', errors='replace')
    root = parse_vmf(text)

    entities = list(nodes_by_name(root, 'entity'))
    entity_classes = Counter(get_prop(e, 'classname') for e in entities)

    lights = []
    for e in entities:
        cls = get_prop(e, 'classname')
        if cls not in {'light', 'light_spot', 'light_dynamic', 'env_projectedtexture'}:
            continue
        lights.append({
            'classname': cls,
            'targetname': get_prop(e, 'targetname'),
            'origin': get_prop(e, 'origin'),
            'light': get_prop(e, '_light'),
            'color': get_prop(e, '_color'),
            'brightness': get_prop(e, '_brightness'),
            'distance': get_prop(e, '_distance'),
            'pitch': get_prop(e, 'pitch'),
            'yaw': get_prop(e, 'yaw'),
            'style': get_prop(e, 'style'),
            'spawnflags': get_prop(e, 'spawnflags'),
        })

    # 世界与实体里的 brush 分开统计
    world = next(iter(nodes_by_name(root, 'world')), {'children': []})
    all_brush = []
    for owner, node in [('world', world)] + [(f'entity:{get_prop(e, "classname")}', e) for e in entities]:
        for s, sides in collect_solids(node):
            planes = brush_face_planes(sides)
            if not planes:
                continue
            pts = [p for pts, _ in planes for p in pts]
            bb = bbox_from_points(pts)
            mats = Counter(m for _, m in planes if m)
            all_brush.append({
                'owner': owner,
                'bbox': bb,
                'materials': dict(mats),
                'side_count': len(sides),
            })

    material_faces = Counter()
    horizontal_faces = []
    for owner, node in [('world', world)] + [(f'entity:{get_prop(e, "classname")}', e) for e in entities]:
        for _, sides in collect_solids(node):
            for side in sides:
                mat = get_prop(side, 'material')
                material_faces[mat] += 1
                pts = points_from_plane(get_prop(side, 'plane'))
                if len(pts) == 3 and abs(pts[0][2] - pts[1][2]) < 0.01 and abs(pts[0][2] - pts[2][2]) < 0.01:
                    horizontal_faces.append({
                        'owner': owner,
                        'z': round(pts[0][2], 1),
                        'material': mat,
                        'x_range': [round(min(p[0] for p in pts), 1), round(max(p[0] for p in pts), 1)],
                        'y_range': [round(min(p[1] for p in pts), 1), round(max(p[1] for p in pts), 1)],
                    })

    # 同包围盒且材质集合相同的 brush 视为重复候选（保守：完全同 bbox）
    bbox_groups = defaultdict(list)
    for b in all_brush:
        key = b['bbox'] + (tuple(sorted(b['materials'].items())),)
        bbox_groups[key].append(b)
    duplicate_groups = []
    for key, items in bbox_groups.items():
        if len(items) > 1:
            duplicate_groups.append({
                'bbox': list(key[:6]),
                'materials': dict(key[6]),
                'count': len(items),
                'owners': [i['owner'] for i in items],
            })

    # 天花板候选：只统计明显为水平面且 z 高于 200 的材质，便于定位高位大面积重复
    ceiling_faces = [f for f in horizontal_faces if f['z'] >= 200]
    ceil_by_mat = Counter(f['material'] for f in ceiling_faces)
    ceil_by_z = Counter(f['z'] for f in ceiling_faces)

    result = {
        'map': 'metro_c2',
        'vmf': str(VMF),
        'vmf_bytes': VMF.stat().st_size,
        'vmf_sha256': __import__('hashlib').sha256(VMF.read_bytes()).hexdigest(),
        'entities': len(entities),
        'entity_classes': dict(entity_classes.most_common()),
        'lights': lights,
        'light_classes': dict(Counter(l['classname'] for l in lights)),
        'brush_total': len(all_brush),
        'world_brushes': sum(1 for b in all_brush if b['owner'] == 'world'),
        'material_face_counts': dict(material_faces.most_common(40)),
        'horizontal_face_top_materials': dict(ceil_by_mat.most_common(20)),
        'horizontal_face_top_z': dict(ceil_by_z.most_common(20)),
        'ceiling_faces_sample': ceiling_faces[:40],
        'duplicate_brush_groups_count': len(duplicate_groups),
        'duplicate_brush_groups_top': sorted(duplicate_groups, key=lambda x: x['count'], reverse=True)[:20],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'VMF_BYTES={result["vmf_bytes"]}')
    print(f'ENTITIES={result["entities"]} BRUSHES={result["brush_total"]} WORLD={result["world_brushes"]}')
    print(f'LIGHTS={result["light_classes"]}')
    print('MATERIALS_TOP=' + json.dumps(result['material_face_counts'], ensure_ascii=False))
    print('CEIL_MATERIALS=' + json.dumps(result['horizontal_face_top_materials'], ensure_ascii=False))
    print('CEIL_Z=' + json.dumps(result['horizontal_face_top_z'], ensure_ascii=False))
    print(f'DUP_GROUPS={result["duplicate_brush_groups_count"]}')
    print(f'OUT={OUT}')


if __name__ == '__main__':
    main()
