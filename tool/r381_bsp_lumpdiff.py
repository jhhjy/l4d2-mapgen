# -*- coding: utf-8 -*-
"""R381：比对两个 BSP 的逐个 lump，判定「本轮只加了点实体、世界几何没动」是否成立。

为什么需要这个判定：
  本轮给 cruise / skyisle 六关补的是 prop_door_rotating_checkpoint（点实体，只带
  model、不带笔刷）与 logic_auto（点实体）。理论上世界几何一个字节都不该变。
  如果几何类 lump 逐字节相同，那么 R374/R375 用 nav_generate 生成的 NAV 对同一批
  可走面仍然有效，只需要把 NAV 头 offset12 的 bsp_size 重新对签（见
  r381_nav_resign.py），不必再花约 402 s/关 重跑六关 nav_generate。

判据（宽口径，只把「必然变」的 lump 视为允许差异）：
  允许差异 = 0 ENTITIES（实体表）、4 VISIBILITY、8 LIGHTING、15 WORLDLIGHTS、
             53 LIGHTING_HDR、54 WORLDLIGHTS_HDR、55/56/58 LEAF_AMBIENT 系列、
             32 DISP_LIGHTMAPS（displacement 光照贴图跟着光照走）。
  其余任何 lump 长度或内容不同 → 视为世界几何变了，NAV 复用不成立，必须重跑 nav_generate。

用法：python tool\\r381_bsp_lumpdiff.py 旧.bsp 新.bsp
退出码：0 = 几何一致（可复用 NAV）；1 = 几何有差异（打印差异 lump 名单）。
"""
from __future__ import annotations

import hashlib
import struct
import sys
from pathlib import Path

# 64 个 lump 里我们会点名打印的（其余按索引报）
LUMP_NAMES = {
    0: "ENTITIES", 1: "PLANES", 2: "TEXDATA", 3: "VERTEXES", 4: "VISIBILITY",
    5: "NODES", 6: "TEXINFO", 7: "FACES", 8: "LIGHTING", 9: "OCCLUSION",
    10: "LEAFS", 11: "FACEIDS", 12: "EDGES", 13: "SURFEDGES", 14: "MODELS",
    15: "WORLDLIGHTS", 16: "LEAF_FACES", 17: "LEAF_BRUSHES", 18: "BRUSHES",
    19: "BRUSHSIDES", 20: "AREAS", 21: "AREAPORTALS", 22: "PORTALS",
    23: "CLUSTERS", 24: "PORTALVERTS", 25: "CLUSTERPORTALS", 26: "DISPINFO",
    27: "ORIGINALFACES", 28: "PHYSDISP", 29: "PHYSCOLLIDE", 30: "VERTNORMALS",
    31: "VERTNORMALINDICES", 32: "DISP_LIGHTMAPS", 33: "DISP_VERTS",
    34: "DISP_FACES", 35: "DISPINFO_HDR", 53: "LIGHTING_HDR",
    54: "WORLDLIGHTS_HDR", 55: "LEAF_AMBIENT", 56: "LEAF_AMBIENT_INDEX",
    58: "LEAF_AMBIENT_INDEX_HDR",
}

# 允许变化的 lump（实体表 / 预计算光照与可见性 / HDR 光照）
ALLOWED = {0, 4, 8, 15, 32, 53, 54, 55, 56, 58}


def read_lumps(path: Path) -> list[bytes]:
    """按 BSP 头读 64 个 lump 的原始字节。"""
    data = path.read_bytes()
    if data[:4] != b"VBSP":
        raise ValueError(f"{path} 不是 VBSP（头 {data[:4]!r}）")
    out = []
    for i in range(64):
        off, ln, _ver, _unc = struct.unpack_from("<iiii", data, 12 + i * 16)
        if ln < 0 or off < 0 or off + ln > len(data):
            out.append(b"")
        else:
            out.append(data[off:off + ln])
    return out


def main() -> int:
    """逐 lump 比对并给出结论。"""
    if len(sys.argv) < 3:
        print("用法：python tool\\r381_bsp_lumpdiff.py 旧.bsp 新.bsp")
        return 2
    old_p, new_p = Path(sys.argv[1]), Path(sys.argv[2])
    old, new = read_lumps(old_p), read_lumps(new_p)
    print(f"OLD {old_p.name} {old_p.stat().st_size:,} B")
    print(f"NEW {new_p.name} {new_p.stat().st_size:,} B")

    geom_diff, other_diff = [], []
    for i in range(64):
        a, b = old[i], new[i]
        if a == b:
            continue
        name = LUMP_NAMES.get(i, f"LUMP{i}")
        sha_a = hashlib.sha1(a).hexdigest()[:12] if a else "-"
        sha_b = hashlib.sha1(b).hexdigest()[:12] if b else "-"
        line = f"  差异 {name:<26} len {len(a):>10,} -> {len(b):>10,}  sha {sha_a} -> {sha_b}"
        if i in ALLOWED:
            other_diff.append(line)
        else:
            geom_diff.append(line)

    if other_diff:
        print("允许差异（实体/光照/可见性）：")
        for ln in other_diff:
            print(ln)
    if geom_diff:
        print("世界几何差异（不可复用 NAV）：")
        for ln in geom_diff:
            print(ln)
        print("VERDICT=GEOM_CHANGED")
        return 1
    print("VERDICT=GEOM_SAME（几何 lump 逐字节一致，NAV 可复用并重签 bsp_size）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
