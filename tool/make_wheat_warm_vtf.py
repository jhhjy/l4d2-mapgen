# -*- coding: utf-8 -*-
"""把官方麦田贴图重染成暖金色，消除近景发黑/发绿的茎叶。

官方 wheatfield01.vtf 是未压缩 RGBA8888（头 104 字节后直接是像素），
srctools 的 VTF.read 读不了这种单 mip 头，所以这里手工解码前 1024×1024。
输出仍是 1024 RGBA8888 + mip 链，放在独立的 materials/models/props_foliage
覆盖目录，打包进 addon 后只影响这张麦田图，不动游戏原文件。
"""
from __future__ import annotations
import os
import struct
import numpy as np
from PIL import Image
from srctools import vtf

GAME = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
SRC = os.path.join(GAME, r"left4dead2\materials\models\props_foliage\wheatfield01.vtf")
OUT_DIR = r"tool\generated\materials\models\props_foliage"
os.makedirs(OUT_DIR, exist_ok=True)

raw = open(SRC, "rb").read()
header_size = struct.unpack_from("<I", raw, 12)[0]
w, h = struct.unpack_from("<HH", raw, 16)
arr = np.frombuffer(raw, dtype=np.uint8, count=w * h * 4, offset=header_size).reshape(h, w, 4)
rgb = arr[..., :3].astype(np.float32)
alpha = arr[..., 3:4].astype(np.uint8)

# 用亮度做重映射：暗部（原来发黑的茎叶）抬到深麦秆棕，亮部保持金黄麦穗。
lum = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114) / 255.0
lum = np.clip(lum, 0, 1)[..., None]
shadow = np.array([100, 72, 28], dtype=np.float32)
mid = np.array([176, 132, 52], dtype=np.float32)
high = np.array([246, 214, 136], dtype=np.float32)
out = shadow[None, None, :] + (mid - shadow)[None, None, :] * np.clip(lum / 0.55, 0, 1)
out = out + (high - mid)[None, None, :] * np.clip((lum - 0.55) / 0.45, 0, 1)
# 去掉原来的绿色偏色，整体往暖黄偏
out *= np.array([1.02, 0.99, 0.90], dtype=np.float32)[None, None, :]
out = np.clip(out, 0, 255).astype(np.uint8)
rgba = np.concatenate([out, alpha], axis=2)

Image.fromarray(rgba, "RGBA").save(r"reports\walk_run\wheatfield01_warm_preview.png")

tex = vtf.VTF(w, h, version=(7, 4))
frame = tex.get()
frame.copy_from(rgba.tobytes())
tex.compute_mipmaps()
out_vtf = os.path.join(OUT_DIR, "wheatfield01.vtf")
with open(out_vtf, "wb") as f:
    tex.save(f, version=(7, 4))
print("written", out_vtf, os.path.getsize(out_vtf))
