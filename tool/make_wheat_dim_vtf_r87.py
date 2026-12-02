# -*- coding: utf-8 -*-
"""R87：把麦田贴图整体压暗并轻微压高光，解决麦秆尖大面积发白。

VMT 的 $color2 在当前 addon 叠加顺序下对这张麦田模型不稳定，
这里直接烘焙 VTF：保留 alpha，RGB 先做 gamma 1.18 压缩高光，再乘 0.82。
输出到独立 zzz_wheat_tone.vpk，按字母序最后加载，确保覆盖旧贴图。
"""
from __future__ import annotations

import os
import struct

import numpy as np
from srctools import vtf

GAME = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
SRC = os.path.join(GAME, r"left4dead2\materials\models\props_foliage\wheatfield01.vtf")
OUT_DIR = r"tool\generated_wheat_r87\materials\models\props_foliage"
os.makedirs(OUT_DIR, exist_ok=True)

raw = open(SRC, "rb").read()
header_size = struct.unpack_from("<I", raw, 12)[0]
w, h = struct.unpack_from("<HH", raw, 16)
arr = np.frombuffer(raw, dtype=np.uint8, count=w * h * 4, offset=header_size).reshape(h, w, 4)
rgb = arr[..., :3].astype(np.float32) / 255.0
alpha = arr[..., 3:4].astype(np.uint8)

# gamma 压缩高光：>0.7 的部分不再线性冲到 1.0，避免麦芒过曝。
rgb = np.power(np.clip(rgb, 0, 1), 1.18) * 0.82
rgb = np.clip(rgb * 255.0, 0, 255).astype(np.uint8)
rgba = np.concatenate([rgb, alpha], axis=2)

tex = vtf.VTF(w, h, version=(7, 4))
frame = tex.get()
frame.copy_from(rgba.tobytes())
tex.compute_mipmaps()
out_vtf = os.path.join(OUT_DIR, "wheatfield01.vtf")
with open(out_vtf, "wb") as f:
    tex.save(f, version=(7, 4))
print("written", out_vtf, os.path.getsize(out_vtf))
