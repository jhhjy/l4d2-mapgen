# -*- coding: utf-8 -*-
"""R562：VTF 读写（只换像素，头原样保留）

实测头字段（两张现网贴图一致）：imageFormat@52、numMips@byte 56、数据从 headerSize 开始。
glass = VTF7.2 hsize 80 / fmt 12(BGRA8888) / 9 mips / 尾部 128B 低分辨率 DXT1 缩略图
roof  = VTF7.4 hsize 104/ fmt 3 (BGR888)  / 10 mips / 尾部 3B
"""
import struct
import numpy as np

def probe(path):
    d = open(path, "rb").read()
    assert d[:4] == b"VTF\0", path
    hsize = struct.unpack_from("<I", d, 12)[0]
    w = struct.unpack_from("<H", d, 16)[0]
    h = struct.unpack_from("<H", d, 18)[0]
    fmt = struct.unpack_from("<I", d, 52)[0]
    nm = d[56]
    bpp = {3: 3, 12: 4, 0: 4}.get(fmt, 0)
    if not bpp:
        raise SystemExit("%s fmt=%d 不支持" % (path, fmt))
    chain = sum(max(1, w >> i) * max(1, h >> i) * bpp for i in range(nm))
    return dict(raw=d, hsize=hsize, w=w, h=h, fmt=fmt, bpp=bpp, nm=nm, chain=chain,
                tail=len(d) - hsize - chain)

def read(path):
    m = probe(path)
    n = m["w"] * m["h"] * m["bpp"]
    a = np.frombuffer(m["raw"], np.uint8, n, m["hsize"]).reshape(m["h"], m["w"], m["bpp"])[::-1]
    return a[:, :, [2, 1, 0]].copy(), m

def write(path_out, rgb, m):
    img = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    levels, cur = [], img
    for _ in range(m["nm"]):
        levels.append(cur)
        nh, nw = max(1, cur.shape[0] // 2), max(1, cur.shape[1] // 2)
        if (nh, nw) == cur.shape[:2]:
            continue
        cur = cur[:nh * 2, :nw * 2].reshape(nh, 2, nw, 2, 3).mean(axis=(1, 3)).round().astype(np.uint8)
    out = bytearray(m["raw"][:m["hsize"]])
    for lv in levels:
        lh, lw = lv.shape[0], lv.shape[1]
        plane = np.empty((lh, lw, m["bpp"]), dtype=np.uint8)
        plane[:, :, 0] = lv[:, :, 2]
        plane[:, :, 1] = lv[:, :, 1]
        plane[:, :, 2] = lv[:, :, 0]
        if m["bpp"] == 4:
            plane[:, :, 3] = 255
        out += plane[::-1].tobytes()
    assert len(out) - m["hsize"] == m["chain"], (len(out) - m["hsize"], m["chain"])
    out += m["raw"][m["hsize"] + m["chain"]:]
    open(path_out, "wb").write(bytes(out))
    return len(out)

def lum(rgb):
    return 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
