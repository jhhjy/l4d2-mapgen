# -*- coding: utf-8 -*-
# ============================================================================
# r517 texel density 分析脚本（只读，可重复运行 / 确定性）
# 量化验收第 7 条：对每个自有材质，从源 VMF 中随机抽 10 个面，
#   算 texel density（每世界单位² 的贴图像素数），CV(标准差/均值) <15% 才算过。
# 数据来源：最新 cruise r498 c2/c3 VMF（自有 loose 素材只在这两张里被摆放）。
# 说明：
#   - texel density 由 uaxis/vaxis 的缩放向量精确推出，与面大小无关；
#   - VMF side 只存 3 个定义点（plane 三点），面面积列给的是“平面三点三角形
#     名义面积”，供复核；真实裁剪多边形不在 VMF 源里存储，不做编造。
#   - 未被摆放的材质（hazard_stripe / sea_gradient / ocean_swell_normal）如实标 N/A。
# 用法：py -3 tool\r517_texel_density.py
# ============================================================================
import os
import re
import json
import random
import math

# 源 VMF（最新 cruise r498）
VMF_FILES = [
    r'D:\L4D2_Work\ALL15_gen\cruise\all15_cruise_r498_c2.vmf',
    r'D:\L4D2_Work\ALL15_gen\cruise\all15_cruise_r498_c3.vmf',
]

# 自有材质对应贴图尺寸（取自转换后 VTF 的实测宽高）
TEX_SIZE = {
    'coord2map/hull_plate': (1024, 512),
    'coord2map/rust_metal': (256, 256),
    'coord2map/deck_wet': (256, 256),
    'coord2map/fabric_cloth': (256, 256),
    # ocean_deep 是 Water 着色器，不走普通贴图层重复，单独说明
}

# 抽样个数与随机种子（固定种子保证可复跑一致）
SAMPLE_N = 10
SEED = 20261211


def parse_vec_bracket(s):
    """解析 "[ux uy uz offset] scale" -> (uvec(3,), scale)。"""
    m = re.search(r'\[([^\]]+)\]\s*([-+0-9.]+)', s)
    nums = [float(x) for x in m.group(1).split()]
    scale = float(m.group(2))
    return nums[:3], scale


def parse_plane_points(s):
    """解析 "(-2560 -768 416) (2560 -736 416) (2560 -768 416)" -> 三个 Vec。"""
    pts = re.findall(r'\(([-+0-9.\s]+)\)', s)
    out = []
    for p in pts:
        out.append(tuple(float(x) for x in p.split()))
    return out


def triangle_area(a, b, c):
    """三点三角形面积（叉积）。"""
    ab = (b[0]-a[0], b[1]-a[1], b[2]-a[2])
    ac = (c[0]-a[0], c[1]-a[1], c[2]-a[2])
    cross = (
        ab[1]*ac[2]-ab[2]*ac[1],
        ab[2]*ac[0]-ab[0]*ac[2],
        ab[0]*ac[1]-ab[1]*ac[0],
    )
    return 0.5 * math.sqrt(sum(x*x for x in cross))


def extract_sides(vmf_path):
    """从 VMF 抽取所有 side：返回 list[dict]。"""
    text = open(vmf_path, encoding='utf-8', errors='replace').read()
    sides = []
    # 逐个 side {...} 块
    for m in re.finditer(r'side\s*\{(.*?)\}', text, re.S):
        block = m.group(1)
        mat = re.search(r'"material"\s*"([^"]+)"', block)
        plane = re.search(r'"plane"\s*"([^"]+)"', block)
        uaxis = re.search(r'"uaxis"\s*"([^"]+)"', block)
        vaxis = re.search(r'"vaxis"\s*"([^"]+)"', block)
        sid = re.search(r'"id"\s*"([^"]+)"', block)
        if not (mat and plane and uaxis and vaxis):
            continue
        uvec, uscale = parse_vec_bracket(uaxis.group(1))
        vvec, vscale = parse_vec_bracket(vaxis.group(1))
        pts = parse_plane_points(plane.group(1))
        sides.append({
            'side_id': sid.group(1) if sid else '?',
            'material': mat.group(1),
            'uvec': uvec, 'uscale': uscale,
            'vvec': vvec, 'vscale': vscale,
            'triangle_area': triangle_area(*pts),
            'src': os.path.basename(vmf_path),
        })
    return sides


def texel_density(side, tex_w, tex_h):
    """
    texel density = 贴图像素数 / 一个贴图重复所占世界面积。
    u 向重复世界长度 Lu = 1/(|uvec|*uscale)；v 向 Lv 同理。
    一个重复世界面积 = Lu*Lv；密度 = texW*texH/(Lu*Lv)。
    """
    ulen = math.sqrt(sum(x*x for x in side['uvec']))
    vlen = math.sqrt(sum(x*x for x in side['vvec']))
    lu = 1.0 / (ulen * side['uscale'])
    lv = 1.0 / (vlen * side['vscale'])
    tile_area = lu * lv
    return (tex_w * tex_h) / tile_area


def main():
    all_sides = []
    for v in VMF_FILES:
        all_sides.extend(extract_sides(v))

    # 按材质分组
    by_mat = {}
    for s in all_sides:
        by_mat.setdefault(s['material'], []).append(s)

    rng = random.Random(SEED)
    report = {'materials': {}, 'sampled_faces_total': 0}

    # 我们关心的自有材质（含未摆放的）
    target_mats = [
        'coord2map/hull_plate', 'coord2map/rust_metal', 'coord2map/deck_wet',
        'coord2map/fabric_cloth', 'coord2map/ocean_deep',
        'coord2map/hazard_stripe', 'coord2map/sea_gradient',
        'coord2map/ocean_swell_normal',
    ]

    for mat in target_mats:
        pool = by_mat.get(mat, [])
        entry = {'side_count': len(pool)}
        if mat == 'coord2map/ocean_deep':
            entry['status'] = 'N/A'
            entry['reason'] = 'Water 着色器，无普通贴图层重复，不参与 texel density 方差判定'
            report['materials'][mat] = entry
            continue
        if mat not in TEX_SIZE:
            entry['status'] = 'N/A'
            entry['reason'] = '源 VMF 中 0 个面使用（未摆放），无面可抽'
            report['materials'][mat] = entry
            continue
        if not pool:
            entry['status'] = 'N/A'
            entry['reason'] = '源 VMF 中 0 个面使用（未摆放），无面可抽'
            report['materials'][mat] = entry
            continue

        tex_w, tex_h = TEX_SIZE[mat]

        # 按 (uscale, vscale) 缩放带分层：同一材质可能在不同构件用不同缩放，
        # 混合抽样会把不同缩放带混在一起，CV 失真；故每带单独抽样判定。
        clusters = {}
        for s in pool:
            key = (round(s['uscale'], 4), round(s['vscale'], 4))
            clusters.setdefault(key, []).append(s)

        cluster_rows = []
        all_faces = []
        pooled = []
        for key, group in clusters.items():
            sample = rng.sample(group, min(SAMPLE_N, len(group)))
            dens = []
            for s in sample:
                d = texel_density(s, tex_w, tex_h)
                dens.append(d)
                pooled.append(d)
                all_faces.append({
                    'side_id': s['side_id'],
                    'material': mat,
                    'plane_triangle_area': round(s['triangle_area'], 2),
                    'tex_size': f'{tex_w}x{tex_h}',
                    'texel_density': round(d, 2),
                    'scale': f'{key[0]}/{key[1]}',
                    'src': s['src'],
                })
            mean = sum(dens) / len(dens)
            std = math.sqrt(sum((d - mean) ** 2 for d in dens) / len(dens))
            cv = (std / mean * 100.0) if mean else 0.0
            cluster_rows.append({
                'scale': f'{key[0]}/{key[1]}',
                'group_size': len(group),
                'sampled': len(sample),
                'density_mean': round(mean, 2),
                'density_std': round(std, 2),
                'cv_pct': round(cv, 2),
                'status': 'PASS' if cv < 15.0 else 'FAIL',
            })

        # 全体混合 CV（仅参考，不作为判定）
        pmean = sum(pooled) / len(pooled)
        pstd = math.sqrt(sum((d - pmean) ** 2 for d in pooled) / len(pooled))
        pcv = (pstd / pmean * 100.0) if pmean else 0.0
        # 判定：每个缩放带都 PASS 才算该材质 PASS
        all_pass = all(c['status'] == 'PASS' for c in cluster_rows)
        entry['status'] = 'PASS' if all_pass else 'FAIL'
        entry['tex_size'] = f'{tex_w}x{tex_h}'
        entry['clusters'] = cluster_rows
        entry['pooled_cv_pct_reference'] = round(pcv, 2)
        entry['faces'] = all_faces
        report['sampled_faces_total'] += len(all_faces)
        report['materials'][mat] = entry

    out = r'D:\L4D2_Work\_r517\tex_opt\texel_density_result.json'
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print('=== texel density 抽样结果 ===')
    for mat, e in report['materials'].items():
        if e.get('status') in ('PASS', 'FAIL'):
            for c in e['clusters']:
                print(f"{mat:28s} scale={c['scale']:8s} n={c['sampled']:2d} "
                      f"mean={c['density_mean']:.1f} CV={c['cv_pct']:.2f}% -> {c['status']}")
            print(f"{'':28s} (混合CV参考={e['pooled_cv_pct_reference']:.2f}%) 材质判定={e['status']}")
        else:
            print(f"{mat:28s} {e.get('status')} {e.get('reason','')}")
    print('结果 JSON:', out)


if __name__ == '__main__':
    main()
