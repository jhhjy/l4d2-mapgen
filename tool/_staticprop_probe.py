# -*- coding: utf-8 -*-
"""
静态道具块定位器

上一版按"lump 34 = GAMELUMP"去读，结果我方图那块是空的、三方图那块又读出一堆
\xff 字节——说明 L4D2 的 lump 编号并不可靠地等同于标准 Source 的编号。
所以这里放弃猜编号，直接遍历 64 个 lump，在每块起始处找静态道具块的魔数，
找到再按字符串字典 + 数量 + staticprop_t 的布局解析。
"""
import struct
import sys

MAGICS = (b"sprp", b"PRPS", b"prps", b"SPRP")


def find_staticprop(d, lumps):
    """遍历 lump，返回第一个像静态道具块的位置。"""
    for i, name, o, ln in lumps:
        if ln < 8:
            continue
        head = d[o:o + 4]
        if head in MAGICS:
            return i, o, ln, head
    return None


def parse(blob):
    """从魔数后开始：跳过模型路径字典，读数量，用整除校验确认结构大小。"""
    pos = 4
    paths = []
    while pos < len(blob):
        b = blob[pos]
        if b < 32 or b > 126:
            break
        end = blob.find(b"\x00", pos)
        if end < 0:
            break
        s = blob[pos:end].decode("ascii", "replace")
        if s:
            paths.append(s)
        pos = end + 1
    if pos + 4 > len(blob):
        return None, paths, "字典后面没有数量字段"
    count = struct.unpack_from("<i", blob, pos)[0]
    body = len(blob) - (pos + 4)
    for sz in (68, 76, 64, 72):
        if body % sz == 0 and body // sz == count:
            return count, paths, f"结构 {sz} B，整除校验通过"
    return count, paths, f"结构对不上（声明 {count}，剩 {body} B）"


def main():
    for p in sys.argv[1:]:
        with open(p, "rb") as f:
            d = f.read()
        version = struct.unpack_from("<i", d, 4)[0]
        base = 12 if version >= 21 else 8
        lumps = []
        for i in range(64):
            o, ln = struct.unpack_from("<ii", d, base + i * 16)
            lumps.append((i, None, o, ln))

        hit = find_staticprop(d, lumps)
        name = p.split("\\")[-1]
        print(f"\n== {name} ==")
        if not hit:
            print("  未找到静态道具块")
            continue
        i, o, ln, magic = hit
        print(f"  找到 lump {i} @ {o}，{ln} B，magic={magic}")
        cnt, paths, note = parse(d[o:o + ln])
        print(f"  静态道具数 = {cnt}   模型路径条数 = {len(paths)}   ({note})")
        for m in paths[:6]:
            print(f"    - {m}")


if __name__ == "__main__":
    main()
