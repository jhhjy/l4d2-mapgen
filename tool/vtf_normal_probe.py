# -*- coding: utf-8 -*-
"""
法线贴图通道体检（支持 BGR888 / DXT5 两种落盘格式）
用途：确认 _n.vtf 解出来的三通道是否符合「切线空间法线」——Z(蓝) 应接近全亮、X/Y 在 128 附近摆动。
若 Z 出现在 R 通道，说明写文件时 RGB/BGR 通道序搞反了，光照同样会错。
用法：python tool/vtf_normal_probe.py <某张 _n.vtf>
"""
import struct
import sys
import numpy as np

FMT = {3: "BGR888", 2: "RGB888", 13: "DXT1", 15: "DXT5", 12: "BGRA8888", 0: "RGBA8888", 1: "ABGR8888"}


def dxt5_decode(data, w, h):
    """解 DXT5（色块 8 字节跟在 alpha 块 8 字节之后）"""
    out = np.zeros((h, w, 4), np.uint8)
    p = 0
    for by in range((h + 3) // 4):
        for bx in range((w + 3) // 4):
            a0, a1 = data[p], data[p + 1]
            bits = int.from_bytes(data[p + 2:p + 8], "little")
            p += 8
            if a0 > a1:
                atab = [a0, a1] + [((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)]
            else:
                atab = [a0, a1] + [((5 - i) * a0 + i * a1) // 5 for i in range(1, 5)] + [0, 255]
            c0, c1 = struct.unpack("<HH", data[p:p + 4])
            idx = int.from_bytes(data[p + 4:p + 8], "little")
            p += 8

            def rgb(c):
                return np.array([((c >> 11) & 0x1F) * 255 // 31,
                                 ((c >> 5) & 0x3F) * 255 // 63,
                                 (c & 0x1F) * 255 // 31], np.int16)

            e0, e1 = rgb(c0), rgb(c1)
            ctab = [e0, e1, (2 * e0 + e1) // 3, (e0 + 2 * e1) // 3]
            for i in range(16):
                y, x = by * 4 + i // 4, bx * 4 + i % 4
                if y < h and x < w:
                    out[y, x, 3] = atab[(bits >> (3 * i)) & 0x7]
                    out[y, x, :3] = ctab[(idx >> (2 * i)) & 0x3]
    return out


def main():
    path = sys.argv[1]
    d = open(path, "rb").read()
    w, h = struct.unpack("<HH", d[16:20])
    fmt_id = struct.unpack("<I", d[52:56])[0]
    fmt = FMT.get(fmt_id, f"fmt{fmt_id}")
    if fmt == "BGR888":
        n = w * h * 3
        raw = np.frombuffer(d[len(d) - n:], np.uint8).reshape(h, w, 3)
        # 文件里存的是 BGR，按格式定义读回来就是 (B,G,R)
        b, g, r = [raw[:, :, i].astype(np.float32) for i in range(3)]
        print(f"  格式 {fmt} {w}x{h}（按 BGR 读取）")
    elif fmt == "DXT5":
        rgba = dxt5_decode(d[len(d) - (w // 4) * (h // 4) * 16:], w, h)
        r, g, b = [rgba[:, :, i].astype(np.float32) for i in range(3)]
        print(f"  格式 {fmt} {w}x{h}；alpha 均值 {rgba[:, :, 3].mean():.0f} 标准差 {rgba[:, :, 3].std():.1f}")
    else:
        print(f"  不支持的格式 {fmt}")
        return
    for name, ch in (("R(x)", r), ("G(y)", g), ("B(z)", b)):
        print(f"  {name}: mean={ch.mean():6.1f} std={ch.std():5.1f} min={ch.min():3.0f} max={ch.max():3.0f}")
    if b.mean() > 200 and r.mean() < 160 and g.mean() < 160:
        print("  判定：符合切线空间法线（Z 在 B 通道、整体近全亮）")
    elif r.mean() > 200 and b.mean() < 160:
        print("  判定：通道序反了 —— Z 落在 R 通道，需修正 RGB/BGR 顺序")
    else:
        print("  判定：不符合标准法线分布，需人工核对生成端")


if __name__ == "__main__":
    main()