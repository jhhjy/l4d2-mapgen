# -*- coding: utf-8 -*-
"""点查询 BSP 面：找出海岛黑面区域附近的水平面/水面材质和光照偏移。
用法：python probe_bsp_faces.py <x> <y> <半径>
"""
import struct
import sys
from pathlib import Path

BSP = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c1.bsp")
X, Y, RAD = map(float, sys.argv[1:4])
b = BSP.read_bytes()
L = [struct.unpack_from("<iiii", b, 12 + 16 * i) for i in range(64)]

def lump(i):
    """取 lump 数据。"""
    return b[L[i][0]:L[i][0] + L[i][1]]

verts = [struct.unpack_from("<fff", lump(3), i) for i in range(0, len(lump(3)), 12)]
edges = [struct.unpack_from("<HH", lump(12), i) for i in range(0, len(lump(12)), 4)]
surf = [struct.unpack_from("<i", lump(13), i)[0] for i in range(0, len(lump(13)), 4)]
strtab = [struct.unpack_from("<i", lump(43), i)[0] for i in range(0, len(lump(43)), 4)]
strdata = lump(44)


def texname(texinfo_index: int) -> str:
    """texinfo -> texdata -> 字符串表名。"""
    ti_off = texinfo_index * 72
    texdata_idx = struct.unpack_from("<i", lump(6), ti_off + 68)[0]
    td_off = texdata_idx * 32
    name_idx = struct.unpack_from("<i", lump(2), td_off + 12)[0]
    off = strtab[name_idx]
    return strdata[off:strdata.find(b"\0", off)].decode("ascii", "ignore")


def face_centroid(first: int, count: int):
    """用 face 的 surfedge 求多边形近似质心。"""
    pts = []
    for k in range(count):
        se = surf[first + k]
        e = edges[abs(se)]
        idx = e[0] if se >= 0 else e[1]
        pts.append(verts[idx])
    return (sum(p[0] for p in pts) / len(pts),
            sum(p[1] for p in pts) / len(pts),
            sum(p[2] for p in pts) / len(pts))


face_count = len(lump(7)) // 56
print(f"faces={face_count} verts={len(verts)} edges={len(edges)}")
for i in range(face_count):
    off = i * 56
    first = struct.unpack_from("<i", lump(7), off + 4)[0]
    count = struct.unpack_from("<h", lump(7), off + 8)[0]
    ti = struct.unpack_from("<h", lump(7), off + 10)[0]
    lightofs = struct.unpack_from("<i", lump(7), off + 20)[0]
    c = face_centroid(first, count)
    if abs(c[0] - X) <= RAD and abs(c[1] - Y) <= RAD and -100 < c[2] < 60:
        print(f"face#{i} c=({c[0]:.0f},{c[1]:.0f},{c[2]:.0f}) tex={texname(ti)} lightofs={lightofs}")
