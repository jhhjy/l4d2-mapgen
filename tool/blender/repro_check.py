# -*- coding: utf-8 -*-
"""复现性校验：用相同 seed 重新生成全部 SMD 文本，与暂存区落盘 SMD 比对 SHA256。"""
import hashlib
from pathlib import Path

import r517_veg_writer as W

STAGING = Path(r"D:\r517_staging\veg")
all_ok = True
for name, family, seed, scheme, material in W.VARIANTS:
    # 按家族重新生成几何三角
    if family == "grass":
        tris = W.gen_grass(seed)
    elif family == "shrub":
        tris = W.gen_shrub(seed)
    else:
        tris, _lod1, _tips = W.gen_tree(seed, scheme)
    smd = W.smd_from_tris(material, tris)
    disk = STAGING / name / f"{name}.smd"
    h_new = hashlib.sha256(smd.encode("utf-8")).hexdigest()
    h_disk = hashlib.sha256(disk.read_bytes()).hexdigest()
    match = h_new == h_disk
    all_ok = all_ok and match
    print(f"{name}: repro={match}")
print("ALL_REPRO=", all_ok)
