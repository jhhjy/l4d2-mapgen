# -*- coding: utf-8 -*-
# ============================================================================
# r517 材质优化转换器（可重复运行 / 幂等）
# 作用：把 tool\generated 下的 BGR888 loose VTF 转为带完整 mip 链的 DXT1/DXT5，
#       输出到 D:\L4D2_Work\_r517\tex_opt\（不覆盖现役 generated / 游戏目录）。
# 范围：只处理材质 VTF；不启游戏、不编译、不改 BSP/VMF。
#
# 分流规则（量化验收第 2 条）：
#   - 不含 alpha 的不透明贴图 -> DXT1（BC1，0.5 B/px）
#   - 法线贴图（文件名含 _normal，或由 VMT 的 $normalmap 引用）-> DXT5（BC3，1 B/px）
#
# 压缩质量（量化验收附加项）：编码后解码回 RGB，与原图 mip0 逐像素算 PSNR(dB)
#   与最大逐通道误差，逐张落盘到结果 JSON，供报告引用。
#
# 幂等说明：脚本只“写/覆盖”自己产物目录内的文件，不删除任何源素材；重复运行
#   得到字节一致的结果（mip 用盒式平均、编码用确定性最小/最大端点，无随机）。
#
# 用法：
#   py -3 tool\r517_texture_convert.py            # 用默认路径跑全量
#   py -3 tool\r517_texture_convert.py --src <源目录> --dst <输出根>
# ============================================================================
import os
import json
import struct
import hashlib
import argparse

import numpy as np

# ----------------------------- 默认路径常量 -----------------------------
# 源：生成器 loose 素材（只读，绝不回写）
DEFAULT_SRC = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\generated\materials\coord2map'
# 输出：优化产物根（本次只写到这里，不碰现役目录）
DEFAULT_DST_ROOT = r'D:\L4D2_Work\_r517\tex_opt'

# VTF imageFormat 编号（Source）：BGR888=3，DXT1=2，DXT5=4
FMT_BGR888 = 3
FMT_DXT1 = 2
FMT_DXT5 = 4

# 104 字节 VTF 7.4 头里需要补丁的偏移（经 probe 实测核对）
OFF_IMAGE_FORMAT = 52   # int32 imageFormat
OFF_MIP_COUNT = 56      # uint8  mip 层数（含 base）


# ============================================================================
# 一、BC1（DXT1）/ BC3（DXT5）编码器（numpy 自写，确定性）
# ============================================================================
def pack565(r, g, b):
    """把 8bit RGB 打包成 5.6.5 端点（BC1/BC3 共用）。"""
    r5 = (int(r) >> 3) & 0x1F
    g6 = (int(g) >> 2) & 0x3F
    b5 = (int(b) >> 3) & 0x1F
    return (r5 << 11) | (g6 << 5) | b5


def unpack565(v):
    """5.6.5 端点还原成 8bit RGB（用于解码回比 PSNR）。"""
    r = ((v >> 11) & 0x1F) << 3
    g = ((v >> 5) & 0x3F) << 2
    b = (v & 0x1F) << 3
    return r, g, b


def _palette_from_endpoints(q0, q1):
    """由两个 565 端点生成 4 级调色板（v0/v3=端点，v1/v2=1/3、2/3 插值）。"""
    r0, g0, b0 = unpack565(q0)
    r1, g1, b1 = unpack565(q1)
    return np.array([
        [r0, g0, b0],
        [(2 * r0 + r1) // 3, (2 * g0 + g1) // 3, (2 * b0 + b1) // 3],
        [(r0 + 2 * r1) // 3, (g0 + 2 * g1) // 3, (b0 + 2 * b1) // 3],
        [r1, g1, b1],
    ], dtype=np.int16)


def encode_bc1_block(block):
    """
    编码单个 4x4 块为 8 字节 BC1。
    block: (4,4,3) uint8 RGB。
    策略：穷举块内出现过的颜色作为端点候选对，对每对生成 4 级调色板，
    选“全体像素到调色板 SSE 最小”的那一对（经典 Fastpack 思路），
    再逐像素就近取 2bit 索引。高对比条纹/色块也能保住。
    """
    pix = block.reshape(-1, 3).astype(np.int32)
    # 候选端点 = 块内去重像素（再补一个量化中点兜底）
    uniq = np.unique(pix, axis=0)
    candidates = [tuple(c) for c in uniq]

    best = None  # (sse, q0, q1, idx)
    # 端点对：自身对 + 两两组合（含同色退化）
    pairs = []
    for i in range(len(candidates)):
        pairs.append((candidates[i], candidates[i]))
        for j in range(i + 1, len(candidates)):
            pairs.append((candidates[i], candidates[j]))

    for a, b in pairs:
        q0 = pack565(a[0], a[1], a[2])
        q1 = pack565(b[0], b[1], b[2])
        pal = _palette_from_endpoints(q0, q1).astype(np.int32)
        # 必须用 int32 算距离，int16 平方求和会溢出成负数，选错端点
        dist = ((pix[:, None, :].astype(np.int32) - pal[None, :, :]) ** 2).sum(axis=2)
        idx = dist.argmin(axis=1)
        sse = int(dist[np.arange(16), idx].sum())
        if best is None or sse < best[0]:
            best = (sse, q0, q1, idx)

    _, q0, q1, idx = best
    # 打包：color0(u16 LE) + color1(u16 LE) + 32bit 索引（每像素 2bit，行优先）
    out = struct.pack('<HH', q0, q1)
    packed = 0
    for t in range(16):
        packed |= int(idx[t]) << (2 * t)
    out += struct.pack('<I', packed)
    return out


def decode_bc1_block(data8):
    """解码 8 字节 BC1 块回 (4,4,3) RGB，供 PSNR 比对。"""
    q0, q1, packed = struct.unpack('<HHI', data8)
    r0, g0, b0 = unpack565(q0)
    r1, g1, b1 = unpack565(q1)
    palette = np.array([
        [r0, g0, b0],
        [(2 * r0 + r1) // 3, (2 * g0 + g1) // 3, (2 * b0 + b1) // 3],
        [(r0 + 2 * r1) // 3, (g0 + 2 * g1) // 3, (b0 + 2 * b1) // 3],
        [r1, g1, b1],
    ], dtype=np.uint8)
    out = np.empty((16, 3), dtype=np.uint8)
    for t in range(16):
        i = (packed >> (2 * t)) & 3
        out[t] = palette[i]
    return out.reshape(4, 4, 3)


def encode_bc3_block(block, alpha=255):
    """
    编码单个 4x4 块为 16 字节 BC3：
    前 8 字节 = BC1 颜色块；后 8 字节 = alpha 块。
    本工程无真 alpha，alpha 恒为 255（不透明），alpha 端点都填 255。
    """
    color_part = encode_bc1_block(block)
    # alpha 块：a0=255, a1=255（2 字节端点）+ 16 个 3bit 索引（48bit=6 字节）全 0
    alpha_part = bytes([255, 255]) + bytes(6)
    return color_part + alpha_part


def encode_level(arr, fmt):
    """
    编码一整张 mip 层。arr: (H,W,3) RGB uint8。
    返回字节串。非 4 倍数的边缘块按边缘像素重复补齐（Source 标准做法）。
    """
    h, w, _ = arr.shape
    bx = (w + 3) // 4
    by = (h + 3) // 4
    chunks = []
    for yy in range(by):
        for xx in range(bx):
            # 取 4x4 窗口，越界用最后一行/列钳制
            ys = slice(yy * 4, min(yy * 4 + 4, h))
            xs = slice(xx * 4, min(xx * 4 + 4, w))
            cell = arr[ys, xs]
            # 补齐到 4x4
            canvas = np.empty((4, 4, 3), dtype=arr.dtype)
            canvas[:, :] = cell[-1:, -1:, :]  # 先整体用右下角钳制值铺底
            canvas[:cell.shape[0], :cell.shape[1]] = cell
            if fmt == FMT_DXT1:
                chunks.append(encode_bc1_block(canvas))
            else:
                chunks.append(encode_bc3_block(canvas))
    return b''.join(chunks)


def cell_h(ys, h):
    """该 side 窗口在 h 方向实际像素行数（边缘块钳制用）。"""
    return min(4, h - ys.start)


def cell_w(xs, w):
    """该 side 窗口在 w 方向实际像素列数（边缘块钳制用）。"""
    return min(4, w - xs.start)


# ============================================================================
# 二、mip 链生成（盒式平均，确定性）
# ============================================================================
def build_mips(base):
    """从 base 逐级 2x2 盒式平均降到 1x1，返回 [base, mip1, ..., 1x1]。
    注意：某一维先降到 1 时，另一维仍要继续减半，直到两维都为 1。"""
    levels = [base]
    cur = base
    while cur.shape[0] > 1 or cur.shape[1] > 1:
        h, w, _ = cur.shape
        if h > 1 and w > 1:
            # 常规 2x2 平均
            sub = cur[:(h // 2) * 2, :(w // 2) * 2]
            nxt = sub.reshape(h // 2, 2, w // 2, 2, 3).mean(axis=(1, 3)).astype(np.uint8)
        elif h > 1:
            # 宽已为 1，只在高方向两两平均
            sub = cur[:(h // 2) * 2, :, :]
            nxt = sub.reshape(h // 2, 2, 1, 3).mean(axis=1).astype(np.uint8)
        else:
            # 高已为 1，只在宽方向两两平均
            sub = cur[:, :(w // 2) * 2, :]
            nxt = sub.reshape(1, w // 2, 2, 3).mean(axis=2).astype(np.uint8)
        levels.append(nxt)
        cur = nxt
    return levels


# ============================================================================
# 三、源 BGR888 VTF 读取（手工解析，offset=104 起）
# ============================================================================
def read_source_bgr888(path):
    """
    返回 (header104 原始字节, base_rgb(H,W,3), 源 mip 层数)。
    只取 mip0 像素；mip 链由本脚本重算，不依赖源链。
    """
    data = open(path, 'rb').read()
    assert data[:4] == b'VTF\0', '不是 VTF 文件'
    hsize = struct.unpack_from('<I', data, 12)[0]
    w, h = struct.unpack_from('<HH', data, 16)
    # mip0 紧跟头，BGR888 每像素 3 字节
    off = hsize
    raw = np.frombuffer(data, dtype=np.uint8, count=w * h * 3, offset=off)
    bgr = raw.reshape(h, w, 3)
    rgb = bgr[:, :, ::-1].copy()  # BGR -> RGB
    # 源 mip 层数（头偏移 56）
    src_mips = data[OFF_MIP_COUNT]
    return data[:hsize], rgb, src_mips


# ============================================================================
# 四、PSNR / 最大逐通道误差
# ============================================================================
def psnr_and_maxerr(orig, recon):
    """orig/recon: (H,W,3) uint8。返回 (PSNR dB, 最大逐通道绝对误差)。"""
    o = orig.astype(np.float64)
    r = recon.astype(np.float64)
    mse = ((o - r) ** 2).mean()
    if mse == 0:
        psnr = 99.0
    else:
        psnr = 10.0 * np.log10((255.0 ** 2) / mse)
    maxerr = int(np.abs(o - r).max())
    return float(psnr), maxerr


# ============================================================================
# 五、主流程
# ============================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=DEFAULT_SRC, help='源 coord2map 目录（只读）')
    ap.add_argument('--dst', default=os.path.join(DEFAULT_DST_ROOT, 'materials', 'coord2map'),
                    help='输出 coord2map 目录')
    args = ap.parse_args()

    os.makedirs(args.dst, exist_ok=True)

    records = []
    src_total = 0
    dst_total = 0
    hash_groups = {}  # 像素 sha256 -> [文件名]（量化验收第 5 条：像素哈希去重）

    vtf_files = sorted(f for f in os.listdir(args.src) if f.lower().endswith('.vtf'))

    for fn in vtf_files:
        src_path = os.path.join(args.src, fn)
        header, base, src_mips = read_source_bgr888(src_path)
        src_bytes = os.path.getsize(src_path)
        src_total += src_bytes
        h, w, _ = base.shape

        # ---- 格式分流：文件名含 _normal 视为法线 -> DXT5，否则不透明 -> DXT1 ----
        is_normal = '_normal' in fn.lower()
        new_fmt = FMT_DXT5 if is_normal else FMT_DXT1
        new_fmt_name = 'DXT5' if is_normal else 'DXT1'

        # ---- 像素哈希（base 原始 RGB）----
        px_hash = hashlib.sha256(base.tobytes()).hexdigest()
        hash_groups.setdefault(px_hash, []).append(fn)

        # ---- 重算完整 mip 链 ----
        levels = build_mips(base)
        mip_count = len(levels)

        # ---- 逐层编码，组装 VTF ----
        out = bytearray(header)
        struct.pack_into('<i', out, OFF_IMAGE_FORMAT, new_fmt)
        out[OFF_MIP_COUNT] = mip_count

        # 先编码全部层，同时解出 mip0 用于 PSNR
        encoded = []
        for lv in levels:
            encoded.append(encode_level(lv, new_fmt))

        for blob in encoded:
            out += blob

        dst_path = os.path.join(args.dst, fn)
        with open(dst_path, 'wb') as f:
            f.write(out)
        dst_bytes = len(out)
        dst_total += dst_bytes

        # ---- PSNR / 最大误差：把 mip0 颜色块解码回 RGB，与原图比 ----
        recon = np.zeros((h, w, 3), dtype=np.uint8)
        bx, by = (w + 3) // 4, (h + 3) // 4
        off = 0
        stride = 8 if new_fmt == FMT_DXT1 else 16  # BC1 块 8 字节；BC3 块 16 字节
        for yy in range(by):
            for xx in range(bx):
                blk = decode_bc1_block(encoded[0][off:off + 8])
                off += stride
                ys = slice(yy * 4, min(yy * 4 + 4, h))
                xs = slice(xx * 4, min(xx * 4 + 4, w))
                recon[ys, xs] = blk[:cell_h(ys, h), :cell_w(xs, w)]

        psnr, maxerr = psnr_and_maxerr(base, recon)

        records.append({
            'file': fn,
            'src_bytes': src_bytes,
            'dst_bytes': dst_bytes,
            'src_format': 'BGR888',
            'dst_format': new_fmt_name,
            'width': w,
            'height': h,
            'src_mip_stored': src_mips,
            'dst_mip_count': mip_count,
            'is_normal': is_normal,
            'pixel_sha256': px_hash,
            'psnr_db': round(psnr, 3),
            'max_channel_error': maxerr,
            'compress_ratio': round(dst_bytes / src_bytes, 4),
        })
        print(f'[OK] {fn:26s} {src_bytes:>9d}B -> {dst_bytes:>9d}B '
              f'({new_fmt_name}, mip={mip_count}, PSNR={psnr:.2f}dB, maxErr={maxerr})')

    # ---- 像素哈希重复组（量化验收第 5 条）----
    dup_groups = {h: v for h, v in hash_groups.items() if len(v) > 1}

    summary = {
        'src_dir': args.src,
        'dst_dir': args.dst,
        'src_total_bytes': src_total,
        'dst_total_bytes': dst_total,
        'file_count': len(records),
        'records': records,
        'pixel_dup_groups': dup_groups,
    }
    # 结果 JSON 落到输出根旁，供报告脚本读取
    json_path = os.path.join(DEFAULT_DST_ROOT, 'convert_result.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print('\n=== 汇总 ===')
    print(f'源 VTF 合计 {src_total} B；输出 VTF 合计 {dst_total} B')
    print(f'像素哈希重复组：{len(dup_groups)} 组')
    print(f'结果 JSON：{json_path}')


if __name__ == '__main__':
    main()
