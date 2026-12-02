# -*- coding: utf-8 -*-
"""把 VMF 里的麦田 prop_static 分配到 4 个几何变体。

用法：python tool/assign_wheat_vmf_variants.py <输入zip> <输出zip>
分配算法与 tool/assign_wheat_variants.py 完全一致（origin 保留 2 位小数哈希），
保证 VMF 源和 BSP 的实例分配能对得上。
"""
from __future__ import annotations

import hashlib
import io
import sys
import tempfile
import zipfile
from pathlib import Path

from srctools.vmf import VMF

BASE = "models/props_foliage/wheat_field_s01.mdl"
VARIANTS = [
    "models/props_foliage/wheat_field_s01.mdl",
    "models/props_foliage/wheat_field_s01_v2.mdl",
    "models/props_foliage/wheat_field_s01_v3.mdl",
    "models/props_foliage/wheat_field_s01_v4.mdl",
]


def pick(origin: str) -> str:
    x, y, z = (float(v) for v in origin.split())
    key = f"{x:.2f},{y:.2f},{z:.2f}".encode("ascii")
    idx = int(hashlib.sha256(key).hexdigest(), 16) % len(VARIANTS)
    return VARIANTS[idx]


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    out = {}
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(src) as zin:
        names = zin.namelist()
        for name in names:
            if not name.lower().endswith(".vmf"):
                continue
            tmp_path = Path(tmp) / name
            tmp_path.write_bytes(zin.read(name))
            vmf = VMF.parse(tmp_path)
            counts = [0] * len(VARIANTS)
            changed = 0
            for ent in vmf.entities:
                if ent["classname"] != "prop_static":
                    continue
                if ent["model"] != BASE:
                    continue
                model = pick(str(ent["origin"]))
                ent["model"] = model
                counts[VARIANTS.index(model)] += 1
                changed += 1
            buf = io.StringIO()
            vmf.export(buf, inc_version=False)
            out[name] = buf.getvalue()
            print(f"{name}: {changed} wheat props -> {counts}")
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for name, text in out.items():
            zout.writestr(name, text)
    print(f"written {dst} ({dst.stat().st_size} B)")


if __name__ == "__main__":
    main()
