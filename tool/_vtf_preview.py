# -*- coding: utf-8 -*-
"""把 VPK 里的 DXT1 贴图解码成 PNG，用来肉眼确认材质长什么样。

为什么需要它：material 名只是文件名，metal_door_02 到底是不是"铁门"看不出来。
srctools 能读 VTF 头，但解码要额外依赖，这里自己解 DXT1（4x4 块 + 565 色）。
"""
import io
import struct
import sys

from PIL import Image
from srctools.vpk import VPK

VPK_PATH = r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk'


def _c565(v):
    """把 16 位 565 展开成 (r,g,b)。"""
    r = (v >> 11) & 0x1F
    g = (v >> 5) & 0x3F
    b = v & 0x1F
    return (r * 255 // 31, g * 255 // 63, b * 255 // 31)


def decode_dxt1(data, w, h):
    """解 DXT1 到 RGB 像素数组（不支持 1bit alpha 的透明块，够看颜色用）。"""
    img = Image.new('RGB', (w, h))
    px = img.load()
    bw = max(1, (w + 3) // 4)
    bh = max(1, (h + 3) // 4)
    off = 0
    for by in range(bh):
        for bx in range(bw):
            if off + 8 > len(data):
                return img
            c0, c1, bits = struct.unpack_from('<HHI', data, off)
            off += 8
            col0 = _c565(c0)
            col1 = _c565(c1)
            for py in range(4):
                for pxx in range(4):
                    idx = (bits >> (2 * (py * 4 + pxx))) & 0x3
                    if idx == 0:
                        c = col0
                    elif idx == 1:
                        c = col1
                    elif idx == 2:
                        c = tuple((col0[i] * 2 + col1[i]) // 3 for i in range(3))
                    else:
                        c = tuple((col0[i] + col1[i] * 2) // 3 for i in range(3))
                    x = bx * 4 + pxx
                    y = by * 4 + py
                    if x < w and y < h:
                        px[x, y] = c
    return img


def decode_dxt5(data, w, h):
    """解 DXT5：颜色块同 DXT1（恒定四色），alpha 用两段插值。

    贴花类材质通常是 DXT5，必须把 alpha 一起解出来才知道花纹落在贴图里的哪个位置。
    """
    img = Image.new('RGBA', (w, h), (40, 40, 40, 255))
    px = img.load()
    bw = max(1, (w + 3) // 4)
    bh = max(1, (h + 3) // 4)
    off = 0
    for by in range(bh):
        for bx in range(bw):
            if off + 16 > len(data):
                return img
            a0 = data[off]
            a1 = data[off + 1]
            abits = int.from_bytes(data[off + 2:off + 8], 'little')
            c0, c1, cbits = struct.unpack_from('<HHI', data, off + 8)
            off += 16
            col0 = _c565(c0)
            col1 = _c565(c1)
            # alpha 调色板：a0 > a1 时是 8 档插值，否则是 6 档 + 全透明/全不透明
            if a0 > a1:
                atab = [a0, a1] + [a0 + (a1 - a0) * i // 7 for i in range(1, 7)]
            else:
                atab = ([a0, a1] + [a0 + (a1 - a0) * i // 5 for i in range(1, 5)]
                        + [0, 255])
            for py in range(4):
                for pxx in range(4):
                    ci = (cbits >> (2 * (py * 4 + pxx))) & 0x3
                    ai = (abits >> (3 * (py * 4 + pxx))) & 0x7
                    if ci == 0:
                        c = col0
                    elif ci == 1:
                        c = col1
                    elif ci == 2:
                        c = tuple((col0[i] * 2 + col1[i]) // 3 for i in range(3))
                    else:
                        c = tuple((col0[i] + col1[i] * 2) // 3 for i in range(3))
                    a = atab[ai] if ai < len(atab) else 255
                    x = bx * 4 + pxx
                    y = by * 4 + py
                    if x < w and y < h:
                        bg = px[x, y]
                        px[x, y] = (c[0] * a // 255 + bg[0] * (255 - a) // 255,
                                    c[1] * a // 255 + bg[1] * (255 - a) // 255,
                                    c[2] * a // 255 + bg[2] * (255 - a) // 255, 255)
    return img


def load_vtf_image(raw):
    """只处理最常见的 7.2 头 + DXT1/DXT5 顶 mip。"""
    if raw[:4] != b'VTF\0':
        raise ValueError('not a vtf')
    major, minor = struct.unpack_from('<II', raw, 4)
    header_size = struct.unpack_from('<I', raw, 12)[0]
    w, h = struct.unpack_from('<HH', raw, 16)
    fmt = struct.unpack_from('<I', raw, 52)[0]
    mip_count = raw[56]
    # 顶 mip 永远在文件末尾，从后往前切最稳，省得算低分辨率缩略图的偏移
    block = 8 if fmt == 13 else 16       # 13 = DXT1, 15 = DXT5
    if fmt == 3:                         # 3 = BGR888，未压缩，精灵常用
        need = w * h * 3
        raw_px = raw[len(raw) - need:]
        img = Image.new('RGB', (w, h))
        px = img.load()
        for i in range(w * h):
            b_, g_, r_ = raw_px[i * 3:i * 3 + 3]
            px[i % w, i // w] = (r_, g_, b_)
        return img, (w, h, 'BGR888', major, minor, header_size, mip_count)
    if fmt == 12:                        # 12 = BGRA8888，天空盒顶面常见
        need = w * h * 4
        raw_px = raw[len(raw) - need:]
        img = Image.new('RGB', (w, h))
        px = img.load()
        for i in range(w * h):
            b_, g_, r_, _a = raw_px[i * 4:i * 4 + 4]
            px[i % w, i // w] = (r_, g_, b_)
        return img, (w, h, 'BGRA8888', major, minor, header_size, mip_count)
    top = max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * block
    data = raw[len(raw) - top:]
    if fmt == 13:
        return decode_dxt1(data, w, h), (w, h, 'DXT1', major, minor, header_size, mip_count)
    if fmt == 15:
        return decode_dxt5(data, w, h), (w, h, 'DXT5', major, minor, header_size, mip_count)
    raise ValueError(f'unsupported format {fmt}')


def main(names):
    v = VPK(VPK_PATH)
    for name in names:
        vtf_name = 'materials/' + name + '.vtf'
        if name.startswith('materials/'):
            vtf_name = name + '.vtf'
        try:
            raw = v[vtf_name].read()
            img, info = load_vtf_image(raw)
            out = name.split('/')[-1] + '.png'
            img.save(out)
            print('OK', name, info, '->', out)
        except Exception as e:                       # 失败只报告，不中断批量
            print('FAIL', name, type(e).__name__, e)


if __name__ == '__main__':
    main(sys.argv[1:])
