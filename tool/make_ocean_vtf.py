# -*- coding: utf-8 -*-
"""生成一张可无缝平铺的海面贴图，并直接写成 Source 的 VTF。
旧版直接用 dev/water（开发用焦散贴图），铺到海面上是一格一格的圆环，像游泳池。
这里用多组整数频率的正弦波叠加，保证左右/上下无缝；同时把波峰压亮、
波谷压暗，做成“晴天外海”的深蓝到青绿层次。
"""
from __future__ import annotations

import os
import numpy as np
from PIL import Image
from srctools import vtf

N = 1024
Y, X = np.mgrid[0:N, 0:N].astype(np.float32)
U = X / N
V = Y / N

# 低频涌浪：频率取整数，平铺时首尾自然衔接
swells = [
    (1, 1, 0.55, 0.2), (2, 1, 0.36, 1.1), (1, 2, 0.30, 2.4),
    (3, 2, 0.22, 0.7), (2, 3, 0.19, 3.1), (4, 1, 0.14, 2.0),
    (1, 4, 0.12, 4.0), (5, 3, 0.09, 5.2), (3, 5, 0.08, 1.7),
]
h = np.zeros((N, N), dtype=np.float32)
for kx, ky, amp, phase in swells:
    h += amp * np.sin(2 * np.pi * (kx * U + ky * V) + phase)
# 高频细浪：只给水面加碎光，不改变大浪走向
for kx, ky, amp, phase in [
    (13, 9, 0.035, 0.3), (21, 17, 0.024, 2.1), (31, 23, 0.016, 4.2),
    (37, 29, 0.012, 1.4), (43, 35, 0.009, 3.3), (57, 41, 0.006, 5.1),
    (11, 27, 0.020, 2.6), (29, 7, 0.018, 4.7),
]:
    h += amp * np.sin(2 * np.pi * (kx * U + ky * V) + phase)

# 归一化到 0..1，并做一次轻微拉伸，避免整张图灰蒙蒙
h = (h - h.min()) / (h.max() - h.min())
h = np.power(h, 0.92)

# 用高度梯度模拟“阳光从左上方打过来”的明暗，让平面的 Unlit 海面也能看出起伏
gx, gy = np.gradient(h)
shade = 1.0 - (gx * 0.85 + gy * 0.45) * 2.8
shade = np.clip(shade, 0.55, 1.38)

# 三段色：深海蓝 -> 外海青 -> 浪峰浅青
deep = np.array([18, 54, 70], dtype=np.float32)
mid = np.array([38, 100, 116], dtype=np.float32)
crest = np.array([112, 166, 172], dtype=np.float32)
t = np.clip((h - 0.12) / 0.88, 0, 1)
t = t * t * (3 - 2 * t)
rgb = deep[None, None, :] + (mid - deep)[None, None, :] * t[..., None]
crest_w = np.clip((h - 0.68) / 0.32, 0, 1)[..., None]
rgb = rgb + (crest - mid)[None, None, :] * crest_w * 0.55
rgb *= shade[..., None]

# 稀疏白浪花：只在最高波峰上出现，避免整片海面变成泡沫
foam = np.clip((h - 0.88) / 0.12, 0, 1)
foam *= np.clip((0.35 + 0.65 * np.clip((gx - gy) * 4.0 + 0.5, 0, 1)), 0, 1)
foam = foam * foam * (3 - 2 * foam)
foam_col = np.array([205, 230, 228], dtype=np.float32)
rgb = rgb * (1 - foam[..., None] * 0.55) + foam_col[None, None, :] * (foam[..., None] * 0.55)

# 少量太阳碎光，增加海面“活着”的感觉
spark = np.clip((h - 0.93) / 0.07, 0, 1) * np.clip((gx * 1.6 + 0.5), 0, 1)
spark = spark * spark
rgb = rgb + np.array([55, 60, 55], dtype=np.float32)[None, None, :] * spark[..., None]

rgb = np.clip(rgb, 0, 255)
# 【2026-11-24】游戏里 HDR 会把深海压暗；先把整体亮度抬 18%，近岸才不是一片黑。
rgb = np.clip(rgb.astype(np.float32) * 1.18, 0, 255).astype(np.uint8)
alpha = np.full((N, N, 1), 255, dtype=np.uint8)
rgba = np.concatenate([rgb, alpha], axis=2)

out_png = r"reports\walk_run\ocean_surface_preview.png"
os.makedirs(os.path.dirname(out_png), exist_ok=True)
Image.fromarray(rgba, "RGBA").save(out_png)

# 写入游戏材质目录（生成器打包时会整目录复制）
out_dir = r"tool\generated\materials\coord2map"
os.makedirs(out_dir, exist_ok=True)
out_vtf = os.path.join(out_dir, "ocean_surface.vtf")
tex = vtf.VTF(N, N, version=(7, 4))
frame = tex.get()
frame.copy_from(rgba.tobytes())
tex.compute_mipmaps()
with open(out_vtf, "wb") as f:
    tex.save(f, version=(7, 4))

print("written", out_png, out_vtf, os.path.getsize(out_vtf))
