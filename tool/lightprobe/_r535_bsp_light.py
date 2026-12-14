#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R535-9 P0：直接读 BSP 的 lightmap，按材质统计"纯黑面"

为什么：截图只能证明"看起来黑"。本脚本把每个面自己的 lightmap 取平均，
按材质聚合，直接回答"哪些材质的面没吃到光、黑到多少"。两版同跑即可定因。

实测本工程 BSP 的 lump 记录是 16 字节，其中 fileofs 在第 1 个 int、filelen 在第 2 个 int
（用 4 字段穷举 + 单调性/越界校验确定，唯一 0 违规的组合）。
face 结构 56 字节；luxel = (sizeX+1)*(sizeY+1) 个 4 字节 RGBA；lightofs<0 或无 style 表示无 lightmap。
"""
import struct
import sys
import collections

L_ENT, L_TEXDATA, L_TEXINFO, L_FACES = 0, 2, 6, 7
L_LIGHT, L_TEXSTR, L_TEXSTRTAB = 8, 43, 44


def lumps(data):
    if data[:4] != b"VBSP":
        raise SystemExit("不是 VBSP")
    n = len(data)
    out = {}
    for i in range(64):
        v = struct.unpack_from("<4i", data, 8 + i * 16)
        ofs, ln = v[1], v[2]
        out[i] = (ofs, ln) if 0 < ofs and 0 <= ofs + ln <= n else (0, 0)
    return out


def analyze(path):
    data = open(path, "rb").read()
    L = lumps(data)
    # texdata -> 名称
    o, n = L[L_TEXDATA]
    name_ids = [struct.unpack_from("<i", data, o + i * 32 + 12)[0] for i in range(n // 32)]
    so, sn = L[L_TEXSTRTAB]
    do, dn = L[L_TEXSTR]
    strbuf = data[do:do + dn]
    names = []
    for i in range(sn // 4):
        off = struct.unpack_from("<i", data, so + i * 4)[0]
        end = strbuf.find(b"\x00", off)
        names.append(strbuf[off:end].decode("utf-8", "replace"))
    o, n = L[L_TEXINFO]
    # texinfo_t = textureVecs[2][4](32B) + lightmapVecs[2][4](32B) + flags(4B) + texdata(4B)
    # → texdata 在 +68，不是 +64（+64 是 flags，读错会把所有面归到一个材质）
    ti = [struct.unpack_from("<i", data, o + i * 72 + 68)[0] for i in range(n // 72)]
    lo, ln = L[L_LIGHT]
    light = data[lo:lo + ln]
    o, n = L[L_FACES]
    stat = collections.defaultdict(lambda: [0, 0, 0, 0.0])  # 面/无LM/黑面/亮度累计
    for i in range(n // 56):
        b = o + i * 56
        texinfo = struct.unpack_from("<h", data, b + 10)[0]
        styles = data[b + 16:b + 20]
        lightofs = struct.unpack_from("<i", data, b + 20)[0]
        sx, sy = struct.unpack_from("<ii", data, b + 36)
        if not (0 <= texinfo < len(ti)) or ti[texinfo] >= len(name_ids):
            continue
        mat = names[name_ids[ti[texinfo]]].lower()
        s = stat[mat]
        s[0] += 1
        if lightofs < 0 or styles[0] == 255:
            s[1] += 1
            continue
        cnt = (sx + 1) * (sy + 1)
        if lightofs + cnt * 4 > len(light):
            continue
        tot = 0
        for k in range(cnt):
            tot += light[lightofs + k * 4] + light[lightofs + k * 4 + 1] + light[lightofs + k * 4 + 2]
        avg = tot / (cnt * 3.0)
        s[3] += avg
        s[2] += 1 if avg < 24 else 0
    return n // 56, stat


def main():
    for label, path in (
        ("A 楔形基线", r"D:\L4D2_Work\_r526\pending\_r533_medium\golden_medium.bsp"),
        ("B 位移面首图", r"D:\L4D2_Work\_r526\pending\_r534_medium\golden_medium.bsp"),
    ):
        nf, stat = analyze(path)
        print(f"===== {label}  面数 {nf}")
        print(f"  {'材质':<42}{'面':>6}{'无LM':>6}{'黑面':>6}{'平均亮度':>9}")
        for mat, (f, nolm, black, sumv) in sorted(stat.items(), key=lambda kv: -kv[1][0])[:16]:
            lit = f - nolm
            print(f"  {mat:<42}{f:>6}{nolm:>6}{black:>6}{(sumv/lit if lit else 0):>9.1f}")
        tot_black = sum(v[2] for v in stat.values())
        tot_lit = sum(v[0] - v[1] for v in stat.values())
        print(f"  → 有 lightmap 面 {tot_lit}，纯黑(avg<24) {tot_black} = {100.0*tot_black/max(tot_lit,1):.1f}%\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())