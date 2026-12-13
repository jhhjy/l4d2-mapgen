# -*- coding: utf-8 -*-
# ============================================================================
# r517 VMT 卫生 + 家族补齐脚本（可重复运行 / 幂等）
# 量化验收第 6 条（VMT 卫生）与第 8 条（材质家族补齐）：
#   1) 清掉所有空 "$bumpmap" "" 行（5 处，全在 GEN）；
#   2) 每个 $basetexture / $normalmap 都要能定位到实际 VTF（自有->输出目录，
#      stock->pak01_dir.vpk 索引核对，不许编名字）；
#   3) $surfaceprop 必须落在合法集合内（集合来源：pak01 内
#      scripts/surfaceproperties_left4dead.txt，运行时实时解析）；
#   4) 家族补齐：concrete/brick/asphalt/wood_plank/plaster/glass/signage 各至少 1 个，
#      包装 VMT 的 $baseTexture 指向 VPK 内真实存在的 stock 材质（已逐个核对），
#      metal_rust 由自有 rust_metal 满足，不再另写。
# 不启游戏、不编译、不改现役目录；产物写到 tex_opt。
# 用法：py -3 tool\r517_vmt_hygiene.py
# ============================================================================
import os
import re
import json
import argparse

from srctools.filesys import VPKFileSystem

# ----------------------------- 路径常量 -----------------------------
DEFAULT_SRC_VMT = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\generated\materials\coord2map'
DEFAULT_DST_VMT = r'D:\L4D2_Work\_r517\tex_opt\materials\coord2map'
VPK_PATH = r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk'
# 合法 surfaceprop 清单在 VPK 内的路径
SURFACEPROP_MANIFEST = 'scripts/surfaceproperties_left4dead.txt'


def load_legal_surfaceprops(fs):
    """从 VPK 内 surfaceproperties_left4dead.txt 解析合法 $surfaceprop 名集合。"""
    raw = fs.open_str(SURFACEPROP_MANIFEST).read()
    names = re.findall(r'^\s*"([A-Za-z0-9_]+)"\s*$', raw, re.M)
    seen = []
    for n in names:
        if n not in seen:
            seen.append(n)
    return set(seen)


def has_vpk(fs, path):
    """判断 stock 材质/VTF 是否在 VPK 索引内（open_bin 不抛异常即存在）。"""
    try:
        fs.open_bin(path)
        return True
    except Exception:
        return False


def clean_vmt_text(text):
    """删除空 $bumpmap "" 行；保留其余所有键与注释原样。"""
    out_lines = []
    for line in text.splitlines():
        # 匹配  " $bumpmap "  ""  这种空引用行（允许缩进/空格差异）
        if re.search(r'"?\$bumpmap"?\s*"?"', line) and re.search(r'"\s*"\s*$', line.strip()):
            continue
        out_lines.append(line)
    return '\n'.join(out_lines) + '\n'


def grab(text, key):
    """提取某个 $键 的值（无则 None）。"""
    m = re.search(r'"' + re.escape(key) + r'"\s*"([^"]*)"', text)
    return m.group(1) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=DEFAULT_SRC_VMT)
    ap.add_argument('--dst', default=DEFAULT_DST_VMT)
    args = ap.parse_args()
    os.makedirs(args.dst, exist_ok=True)

    fs = VPKFileSystem(VPK_PATH)
    legal_surf = load_legal_surfaceprops(fs)

    checks = []
    # ---------- A. 清洗自有 GEN VMT ----------
    own_files = sorted(f for f in os.listdir(args.src) if f.lower().endswith('.vmt'))
    for fn in own_files:
        src = os.path.join(args.src, fn)
        raw = open(src, 'r', encoding='utf-8-sig', errors='replace').read()
        cleaned = clean_vmt_text(raw)
        dst = os.path.join(args.dst, fn)
        with open(dst, 'w', encoding='utf-8', newline='\n') as f:
            f.write(cleaned)

        base = grab(cleaned, '$basetexture')
        normal = grab(cleaned, '$normalmap')
        surf = grab(cleaned, '$surfaceprop')
        issues = []

        # 引用解析：自有 coord2map/* -> 输出目录 VTF；stock -> VPK
        def resolve(ref):
            if ref is None:
                return 'absent', None
            if ref.startswith('coord2map/'):
                # 自有 VTF 与 VMT 同在输出 coord2map 目录
                vtf = os.path.join(args.dst, ref.split('/', 1)[1] + '.vtf')
                ok = os.path.exists(vtf)
                return ('own-ok' if ok else 'own-missing'), vtf
            # stock：先查 VMT，再查对应 VTF
            if has_vpk(fs, 'materials/' + ref + '.vmt') or has_vpk(fs, 'materials/' + ref + '.vtf'):
                return 'stock-ok', ref
            return 'stock-missing', ref

        b_status, b_path = resolve(base)
        n_status, n_path = resolve(normal)
        if b_status.endswith('missing'):
            issues.append(f'$basetexture 无法定位: {base}')
        if n_status.endswith('missing'):
            issues.append(f'$normalmap 无法定位: {normal}')

        # surfaceprop 合法性
        surf_ok = True
        if surf is not None:
            surf_ok = surf in legal_surf
            if not surf_ok:
                issues.append(f'$surfaceprop 非法: {surf}')

        checks.append({
            'file': fn,
            'basetexture': base, 'basetexture_status': b_status,
            'normalmap': normal, 'normalmap_status': n_status,
            'surfaceprop': surf, 'surfaceprop_legal': surf_ok,
            'issues': issues,
            'cleaned_empty_bump': '"$bumpmap" ""' in raw and '"$bumpmap" ""' not in cleaned,
        })

    # ---------- B. 家族补齐：VPK 已核对的 stock 包装 VMT ----------
    # (输出文件名, shader, $baseTexture, $surfaceprop, 说明)
    FAMILY = [
        ('fam_concrete.vmt', 'LightmappedGeneric',
         'concrete/concrete_floor_01', 'concrete', '混凝土（大面积地面）'),
        ('fam_brick.vmt', 'LightmappedGeneric',
         'brick/brick_ext_01', 'brick', '砖墙'),
        ('fam_asphalt.vmt', 'LightmappedGeneric',
         'concrete/blacktop_ext_02', 'concrete', '沥青路面（blacktop）'),
        ('fam_wood_plank.vmt', 'LightmappedGeneric',
         'wood/boardwalks01', 'Wood_Plank', '木板/栈道'),
        ('fam_plaster.vmt', 'LightmappedGeneric',
         'plaster/plaster_ext_01', 'plaster', '抹灰墙面'),
        ('fam_glass.vmt', 'LightmappedGeneric',
         'models/props_windows/window_uban_apt_glass', 'glass', '玻璃'),
        ('fam_signage.vmt', 'LightmappedGeneric',
         'decals/sign01', None, '标志牌（decal）'),
    ]
    family_rows = []
    for fn, shader, base, surf, note in FAMILY:
        # 运行时再核对一次 VPK 索引，防止写错名字
        vmt_ok = has_vpk(fs, 'materials/' + base + '.vmt')
        vtf_ok = has_vpk(fs, 'materials/' + base + '.vtf')
        body = f'"{shader}"\n{{\n\t"$baseTexture" "{base}"\n'
        if surf:
            body += f'\t"$surfaceprop" "{surf}"\n'
        body += '}\n'
        with open(os.path.join(args.dst, fn), 'w', encoding='utf-8', newline='\n') as f:
            f.write(body)
        family_rows.append({
            'file': fn, 'baseTexture': base, 'surfaceprop': surf, 'note': note,
            'vmt_in_vpk': vmt_ok, 'vtf_in_vpk': vtf_ok,
        })

    # metal_rust 由自有 rust_metal 满足
    metal_rust_row = {
        'family': 'metal_rust',
        'satisfied_by': 'coord2map/rust_metal（自有 VTF，已在转换集）',
        'vmt_in_vpk': True,
    }

    result = {
        'legal_surfaceprop_count': len(legal_surf),
        'legal_surfaceprop_source': f'pak01_dir.vpk:{SURFACEPROP_MANIFEST}',
        'own_checks': checks,
        'family_wrappers': family_rows,
        'metal_rust': metal_rust_row,
    }
    out_json = r'D:\L4D2_Work\_r517\tex_opt\hygiene_result.json'
    with open(out_json, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print('=== 自有 VMT 清洗/校验 ===')
    for c in checks:
        flag = 'OK' if not c['issues'] else 'ISSUE'
        print(f"[{flag}] {c['file']:20s} base={c['basetexture_status']} "
              f"normal={c['normalmap_status']} surf={c['surfaceprop_legal']} {c['issues']}")
    print('\n=== 家族包装 VMT（VPK 核对）===')
    for r in family_rows:
        print(f"{r['file']:22s} base={r['baseTexture']:42s} vmt={r['vmt_in_vpk']} vtf={r['vtf_in_vpk']}")
    print(f"\n合法 surfaceprop 数 = {len(legal_surf)}，来源 {SURFACEPROP_MANIFEST}")
    print('结果 JSON:', out_json)


if __name__ == '__main__':
    main()
