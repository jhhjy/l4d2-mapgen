# -*- coding: utf-8 -*-
"""把麦田静态 prop 分配到 4 个几何变体，打散同模型重复。

用法：python tool/assign_wheat_variants.py <输入.bsp> <输出.bsp>
只处理模型路径为 models/props_foliage/wheat_field_s01.mdl 的静态 prop；
按 origin 做稳定哈希，保证同一张图每次分配结果一致。
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

from srctools.bsp import BSP

BASE = "models/props_foliage/wheat_field_s01.mdl"
VARIANTS = [
    "models/props_foliage/wheat_field_s01.mdl",
    "models/props_foliage/wheat_field_s01_v2.mdl",
    "models/props_foliage/wheat_field_s01_v3.mdl",
    "models/props_foliage/wheat_field_s01_v4.mdl",
]


def pick(origin) -> str:
    key = f"{origin.x:.2f},{origin.y:.2f},{origin.z:.2f}".encode("ascii")
    idx = int(hashlib.sha256(key).hexdigest(), 16) % len(VARIANTS)
    return VARIANTS[idx]


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    bsp = BSP(src)
    counts = [0] * len(VARIANTS)
    changed = 0
    for prop in bsp.props:
        if str(prop.model) != BASE:
            continue
        model = pick(prop.origin)
        prop.model = model
        counts[VARIANTS.index(model)] += 1
        changed += 1
    bsp.save(dst)
    print(f"assigned {changed} wheat props -> {dst}")
    for name, count in zip(VARIANTS, counts):
        print(f"  {name}: {count}")


if __name__ == "__main__":
    main()
