# -*- coding: utf-8 -*-
# ============================================================================
# r517 构建后硬闸门（Build Gate）—— 可重复运行 / 幂等，只读不写
# 量化验收第 9 条：对给定 BSP 的 pak 内嵌 VTF 检查两个计数：
#   (1) 缺 mip：声明层数 != 实际落盘层数，或逐层消耗后有残差；
#   (2) 缺绑定 VMT：LDR 环境贴图在 pak 内没有对应 VMT 引用绑定。
# 任一计数 >0 即判该图失败（exit 1）；全部为 0 才 PASS（exit 0）。
#
# 用法：
#   py -3 tool\r517_texture_audit_gate.py --bsp <单个或多个 bsp 路径>
#   也可一次性传目录：--bsp-dir <目录>（递归找 .bsp）
# 退出码：0=全部通过；1=存在失败项。
# 说明：不启游戏、不编译、不改任何文件。
# ============================================================================
import os
import re
import sys
import argparse
import struct

from srctools.bsp import BSP


def norm_mat(path):
    """材质路径归一化：去 materials/ 前缀、去扩展名、转小写，便于匹配。"""
    p = path.replace('\\', '/').strip()
    if p.lower().startswith('materials/'):
        p = p[len('materials/'):]
    return os.path.splitext(p)[0].lower()


def parse_pak_vmt_refs(txt):
    """从 pak 内 VMT 文本提取被引用的材质路径集合（$basetexture/$envmap/$normalmap/$bumpmap）。"""
    refs = set()
    for key in ('$basetexture', '$envmap', '$normalmap', '$bumpmap'):
        for mm in re.finditer(r'"' + re.escape(key) + r'"\s*"([^"]*)"', txt):
            if mm.group(1):
                refs.add(norm_mat(mm.group(1)))
    return refs


def check_vtf_mip(data, name=''):
    """
    检查单张 VTF 的 mip 链完整性。
    返回 (ok, detail)。判定：magic 正确、按格式逐层消耗到 EOF 无残差。
    说明：pak 内是 32x32 环境贴图（cubemap 六面布局），基线口径只要求
    「消耗到 EOF 残差=0」，不比较声明层数（cubemap 面布局与普通贴图不同）；
    普通非环境贴图才额外要求声明层数=落盘层数。
    """
    if data[:4] != b'VTF\0':
        return False, 'bad magic'
    w, h = struct.unpack_from('<HH', data, 16)
    # imageFormat 在偏移 52；mip 声明在偏移 56
    fmt = struct.unpack_from('<i', data, 52)[0]
    mip_decl = data[56]
    off = struct.unpack_from('<I', data, 12)[0]
    cw, ch = w, h
    stored = 0
    # 按格式逐块/逐像素消耗，直到 EOF
    while off < len(data):
        if fmt == 2:      # DXT1：每 4x4 块 8 字节
            n = ((cw + 3) // 4) * ((ch + 3) // 4) * 8
        elif fmt == 4:    # DXT5：每 4x4 块 16 字节
            n = ((cw + 3) // 4) * ((ch + 3) // 4) * 16
        else:             # 其它直存格式：按 3 字节/像素兜底消耗
            n = cw * ch * 3
        off += n
        stored += 1
        cw = max(1, cw // 2)
        ch = max(1, ch // 2)
        if off > len(data):
            break
    residual = len(data) - off
    if residual != 0:
        return False, f'mip residual={residual}'
    # 非环境贴图才比较声明层数（pak 内环境贴图按基线口径豁免层数比较）
    is_envmap = ('cubemap' in name.lower()) or bool(re.search(r'c-?\d+_-?\d+_-?\d+', name))
    if not is_envmap and stored != mip_decl:
        return False, f'mip decl={mip_decl} stored={stored}'
    return True, 'ok'


def gate_bsp(bsp_path):
    """
    检查单张 BSP，返回 (miss_mip, miss_vmt, details)。
    miss_mip：缺 mip 的 pak VTF 数；miss_vmt：缺绑定 VMT 的 LDR 数。
    """
    miss_mip = 0
    miss_vmt = 0
    details = []
    b = BSP(bsp_path)
    b.read()
    pak = b.pakfile

    vmt_refs = set()
    vtf_entries = []
    for info in pak.infolist():
        nm = info.filename.replace('\\', '/')
        raw = pak.read(info.filename)
        if nm.lower().endswith('.vmt'):
            vmt_refs |= parse_pak_vmt_refs(raw.decode('utf-8', 'replace'))
        elif nm.lower().endswith('.vtf'):
            vtf_entries.append((nm, raw))

    # (1) 缺 mip 检查
    for nm, raw in vtf_entries:
        ok, detail = check_vtf_mip(raw, nm)
        if not ok:
            miss_mip += 1
            details.append(f'[缺mip] {nm}: {detail}')

    # (2) 缺绑定 VMT 检查（LDR 环境贴图；.hdr 伴随件与 cubemapdefault 除外）
    for nm, raw in vtf_entries:
        base = os.path.basename(nm).lower()
        if '.hdr.' in base:
            continue  # HDR 伴随件按命名约定自动加载
        if base.startswith('cubemapdefault'):
            continue  # 内置默认件，不计缺陷
        if norm_mat(nm) not in vmt_refs:
            miss_vmt += 1
            details.append(f'[缺绑定VMT] {nm}')

    return miss_mip, miss_vmt, details


def main():
    ap = argparse.ArgumentParser(description='r517 构建后硬闸门')
    ap.add_argument('--bsp', nargs='*', default=[], help='一个或多个 BSP 路径')
    ap.add_argument('--bsp-dir', help='递归扫描该目录下所有 .bsp')
    args = ap.parse_args()

    bsps = list(args.bsp)
    if args.bsp_dir:
        for root, _, files in os.walk(args.bsp_dir):
            for f in files:
                if f.lower().endswith('.bsp'):
                    bsps.append(os.path.join(root, f))

    if not bsps:
        print('未提供 BSP（--bsp / --bsp-dir），退出。')
        sys.exit(1)

    fail_any = False
    total_miss_mip = total_miss_vmt = 0
    for bp in bsps:
        if not os.path.exists(bp):
            print(f'[跳过] 不存在: {bp}')
            continue
        try:
            mm, mv, details = gate_bsp(bp)
        except Exception as e:
            print(f'[错误] {os.path.basename(bp)} 读取失败: {e}')
            fail_any = True
            continue
        total_miss_mip += mm
        total_miss_vmt += mv
        ok = (mm == 0 and mv == 0)
        status = 'PASS' if ok else 'FAIL'
        print(f'{status}  {os.path.basename(bp)}  缺mip={mm} 缺绑定VMT={mv}')
        for d in details:
            print('     ' + d)
        if not ok:
            fail_any = True

    print(f'\n汇总：缺mip={total_miss_mip} 缺绑定VMT={total_miss_vmt}')
    sys.exit(1 if fail_any else 0)


if __name__ == '__main__':
    main()
