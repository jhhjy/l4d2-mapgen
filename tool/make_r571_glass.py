# -*- coding: utf-8 -*-
"""make_r571_glass.py —— R571 真透明玻璃材质：coord2map/curtain_glass（RGBA8888，自带 alpha）。

背景（R570 实拍定性）：
  R565 的 curtain_glass.vtf 是 BGR888 无 alpha 的「玻璃格子+浅灰铝框」印刷图，VMT 里
  写 $translucent 1 没有 alpha 可乘，引擎按不透明渲染；实拍 F8/廊桥全是“贴图墙”。
  R571 起：
    1) 贴图改为 RGBA8888：玻璃区 alpha≈70（约 27% 不透明度，保留淡青灰反射/污渍），
       不再画死铝框格（竖梃/横梁由几何铝框承担，避免“画出来的网格”）；
    2) VMT 用 LightmappedGeneric + $translucent 1 + $nocull 1 + env_cubemap 反射，
       让内外都能看穿并在掠射角带天空高光；
    3) 同时生成一张不带网格、只用于大面幕墙的浅色反射噪声，保证 576u 一铺不显重复。
输出：materials/coord2map/curtain_glass.vtf/.vmt，镜像到游戏 left4dead2/materials/coord2map。
"""
from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
from PIL import Image
from srctools.vtf import VTF, ImageFormats, VTFFlags

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
REPO_MAT = REPO / "materials" / "coord2map"
GAME_MAT = GAME / "materials" / "coord2map"
N = 1024


def fbm(rng, res=8, octaves=4):
    """低分辨率随机场双三次放大（与 R565 纹理生成同口径，便于复用）。"""
    acc = np.zeros((N, N), np.float32)
    amp = 1.0
    tot = 0.0
    for _ in range(octaves):
        small = (rng.random((res, res)) * 255).astype(np.uint8)
        img = Image.fromarray(small).resize((N, N), Image.BICUBIC)
        acc += amp * (np.asarray(img, np.float32) / 255.0)
        tot += amp
        amp *= 0.5
        res = min(N, res * 2)
    return acc / tot


def make_glass():
    """生成真透明玻璃贴图：RGB=淡青灰玻璃带天空渐变/斜向反光，A=透明度（约 55–110）。"""
    rng = np.random.default_rng(20261219)
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) / (N - 1)
    # 【R574】学习批（幕墙实景参考）：旧版两条斜向反光带在 576u 平铺后会在整面幕墙反复出现
    #   “//” 白斜纹，是“外体像贴图”的直接来源。改为低频竖向天空渐变 + 大尺度云影噪声，
    #   去掉所有斜向条带，让玻璃只保留冷蓝灰色相与自然明暗过渡，反射交给 VMT 的 env_cubemap。
    grad = 0.78 + 0.22 * (1.0 - yy)             # 上亮下暗（贴图 V=0 顶部）
    cloud = fbm(rng, 4, 3)                      # 大尺度云影/镀膜不均（无周期条带）
    noise = fbm(rng, 8, 4)                      # 细噪声：轻微污渍/玻璃厚度不均
    r = np.clip(0.115 * grad + 0.030 * (cloud - 0.5) + (noise - 0.5) * 0.018, 0, 1)
    g = np.clip(0.185 * grad + 0.038 * (cloud - 0.5) + (noise - 0.5) * 0.020, 0, 1)
    b = np.clip(0.285 * grad + 0.050 * (cloud - 0.5) + (noise - 0.5) * 0.024, 0, 1)
    # alpha：冷蓝灰半透（约 0.36~0.50 不透明），去掉条带高 alpha 区，内外视线更通透
    a = np.clip(0.42 + 0.07 * (cloud - 0.5) + 0.03 * (1.0 - yy) + (noise - 0.5) * 0.025, 0.34, 0.52)
    rgba = np.stack([r, g, b, a], axis=-1)
    rgba8 = (rgba * 255.0 + 0.5).astype(np.uint8)
    return Image.fromarray(rgba8, "RGBA")


def write_vtf_rgba(path: Path, img: Image.Image) -> None:
    """保存未压缩 RGBA8888 + mip 链；alpha 保留给 $translucent。"""
    w, h = img.size
    vtf = VTF(w, h, version=(7, 4), fmt=ImageFormats.RGBA8888, bump_scale=1.0)
    # 【R571c 关键修复】RGBA8888 必须显式置 EIGHTBITALPHA 标志，否则引擎把 alpha 当无效通道、
    #   $translucent 1 退化成不透明（实测 R571 首版 VTF flags=EMPTY，F8/廊桥全成蓝灰“贴图墙”）；
    #   对照 stock glass/hotel_glass001.vtf flags=EIGHTBITALPHA。DXT5 由写入器自动带此标志，
    #   未压缩 RGBA8888 不会自动带，必须在 save 前手动或上。
    vtf.flags |= VTFFlags.EIGHTBITALPHA
    frame = vtf.get()
    frame.copy_from(img.tobytes(), ImageFormats.RGBA8888)
    vtf.compute_mipmaps()
    with path.open("wb") as f:
        vtf.save(f)


def main():
    REPO_MAT.mkdir(parents=True, exist_ok=True)
    GAME_MAT.mkdir(parents=True, exist_ok=True)
    img = make_glass()
    write_vtf_rgba(REPO_MAT / "curtain_glass.vtf", img)
    # 自检：回读 alpha 统计
    with (REPO_MAT / "curtain_glass.vtf").open("rb") as _f:
        v = VTF.read(_f)
        fr = v.get()
        back = fr.to_PIL()
    alpha = np.asarray(back.convert("RGBA"), np.uint8)[:, :, 3].reshape(-1)
    print("VTF", v.width, v.height, "alpha mean=%.1f min=%d max=%d" % (
        float(alpha.mean()), int(alpha.min()), int(alpha.max())))
    vmt = '''"LightmappedGeneric"
{
	"$basetexture" "coord2map/curtain_glass"
	"$surfaceprop" "glass"
	"$translucent" "1"
	"$nocull" "1"
	"$phong" "1"
	"$phongexponent" "160"
	"$phongboost" "0.85"
	"$phongtint" "[0.62 0.72 0.82]"
	"$phongfresnelranges" "[0.08 0.28 0.75]"
	"$envmap" "env_cubemap"
	"$envmapsaturation" "0.65"
	"$envmaptint" "[0.34 0.43 0.55]"
	"$envmapcontrast" "0.75"
	"%keywords" "l4d2,city,glass"
}
'''
    (REPO_MAT / "curtain_glass.vmt").write_text(vmt, encoding="ascii")
    for ext in ("vtf", "vmt"):
        shutil.copy2(REPO_MAT / f"curtain_glass.{ext}", GAME_MAT / f"curtain_glass.{ext}")
    print("deployed ->", GAME_MAT / "curtain_glass.vtf")
    # 同时存一张 PNG 预览供人眼核对（非游戏读取）
    img.convert("RGB").save(REPO_MAT / "curtain_glass_preview.png")


if __name__ == "__main__":
    main()



