# -*- coding: utf-8 -*-
"""
R605 胡桃木竖向格栅饰面材质（walnut_fluted）
=====================================================================
目的：
  R603-Q5 为了让 c1/c2 的塔楼门厅有“胡桃木格栅”质感，用 24 根 3D 细木条刷做门墙；
  c3 因旧基线 8187/8192 刷子逼近 vbsp MAX_MAP_BRUSHES，只能传 --lobby-gate-style plain
  退回 4 刷平板，造成三图门厅样式不统一，且每张图白白吃掉 26 把刷子。

  本脚本生成一张 512×512 可无缝平铺的胡桃木圆棱格栅饰面（32 道竖向半圆棱 + 深槽），
  配套法线贴图让 Source 动态高光沿棱面起伏；门厅门墙改成 4 刷整板贴该材质：
    - 三图门厅样式完全统一（删除 plain/grille 分叉）；
    - c1/c2 各少 26 把刷子（旧格栅 30 刷→统一整板 4 刷），c3 保持 8187 把（不再因样式分叉碰 8192 上限）；
    - 近景读作建筑级“胡桃木格栅墙板”，不是三合板平面，也比 8u 宽 3D 木条更细密精致。

设计口径：
  - 512px 宽铺 32 道棱 → 每道 16px；VMF uv=0.242 时 512*0.242≈124u 刚好铺满
    一扇 124u 宽的翼墙，每道棱约 3.9u（≈9.8cm），符合真实胡桃木格栅板比例。
  - 贴图上下无缝：全部木纹噪声用整数频率正弦叠加，v 方向首尾天然衔接。
  - 反照率烘焙“棱面受光/槽底压暗”，法线再提供高光，夜景近景也有立体层次。

用法：
  python tool/make_r605_walnut_fluted.py --no-deploy
  python tool/make_r605_walnut_fluted.py
"""
import argparse
import hashlib
import os

import numpy as np
from PIL import Image
from srctools.vtf import VTF, ImageFormats, VTFFlags

OUT_DIR = r"D:\L4D2_Work\_r605_walnut_diag"
REPO_MAT = r"D:\L4D2_Work\repo\materials\coord2map"
GAME_MAT = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map"

SIZE = 512
FLUTES = 32          # 竖向半圆棱道数：512/32=16px 一道
name = "walnut_fluted"

VMT = '''"LightmappedGeneric"
{
\t"$basetexture" "coord2map/walnut_fluted"
\t"$bumpmap" "coord2map/walnut_fluted_normal"
\t"$surfaceprop" "wood"
\t"$phong" "1"
\t"$phongexponent" "34"
\t"$phongboost" "0.12"
\t"$phongtint" "[0.62 0.48 0.36]"
\t"$phongfresnelranges" "[0.05 0.22 0.55]"
\t"%keywords" "l4d2,city,facade"
}
'''


def write_vtf_bgr(path, img, normal=False):
    """写未压缩 BGR888 VTF 7.4 带完整 mip 链；法线贴图加 NORMAL 标记。"""
    w, h = img.size
    flags = VTFFlags.NORMAL if normal else VTFFlags(0)
    vtf = VTF(w, h, version=(7, 4), flags=flags, fmt=ImageFormats.BGR888, bump_scale=1.0)
    frame = vtf.get()
    arr = np.asarray(img.convert("RGB"), np.uint8)[:, :, ::-1].copy()
    frame.copy_from(arr.tobytes(), ImageFormats.BGR888)
    vtf.compute_mipmaps()
    with open(path, "wb") as f:
        vtf.save(f)


def tileable_wood_grain(seed=60502):
    """生成 512×512 上下/左右都可无缝平铺的胡桃木细纹场，返回 [-1,1] 浮点数组。"""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    u = xx / SIZE
    v = yy / SIZE
    grain = np.zeros((SIZE, SIZE), np.float32)
    # 竖向木纹：x 方向高频、y 方向低频，全部用整数波数确保 512 边界完全无缝
    for _ in range(18):
        kx = int(rng.integers(12, 96))        # 横向细密波纹
        ky = int(rng.integers(1, 5))          # 纵向拉长
        amp = float(rng.uniform(0.25, 1.0))
        ph = float(rng.uniform(0, 2 * np.pi))
        grain += amp * np.sin(2 * np.pi * (kx * u + ky * v) + ph)
    grain /= 10.0
    return np.clip(grain, -1.0, 1.0)


def make_panel():
    """生成反照率图、法线图，返回 (PIL RGB albedo, PIL RGB normal, stats dict)。"""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    # 每道棱内部相位 t∈[0,1)，中心 0.5 最高，槽底两端最低
    phase = (xx / SIZE * FLUTES) % 1.0
    t = phase - 0.5
    # 半圆棱轮廓：cos^0.62 使顶面更圆润但保留清晰槽线
    profile = np.clip(np.cos(np.pi * t), 0.0, 1.0) ** 0.62

    # 槽底与棱侧烘焙明暗：亮面在棱中心偏左，右坡略压暗，槽内深褐
    light = 0.34 + 0.78 * profile
    # 轻微横向受光差：槽中心两侧有极细的高光/暗边，夜景里仍能读出一道道圆棱
    side_l = np.clip((np.sin(np.pi * t) * 0.10), -0.08, 0.08)
    light = light + side_l * profile

    # 胡桃木底色（漫反射，偏暖但不发橙；夜景暖灯下读成深胡桃木）
    base = np.array([104.0, 68.0, 43.0], np.float32)
    grain = tileable_wood_grain()
    # 每道棱的纹理相位略错开，避免 32 道棱出现机械重复的同一列木纹
    shift = (np.floor(xx / (SIZE / FLUTES)) * 37).astype(np.int32) % SIZE
    grain_shift = np.take_along_axis(grain, (np.arange(SIZE)[None, :] + shift) % SIZE, axis=1)
    # 木纹调色：整体 ±7% 明暗，并让红色通道随纹理稍暖
    wg = 1.0 + 0.075 * grain_shift
    col = base[None, None, :] * light[:, :, None] * wg[:, :, None]
    col[:, :, 0] *= 1.0 + 0.018 * grain_shift
    col[:, :, 2] *= 1.0 - 0.015 * grain_shift

    # 槽底再压暗一点，避免低角度平光下糊成一片
    groove = np.clip(1.0 - profile * 2.2, 0.0, 1.0)
    col *= (1.0 - 0.36 * groove)[:, :, None]

    # 极细木孔（高频小点）：幅度低，不产生噪点感
    rng = np.random.default_rng(60503)
    pores = rng.normal(0.0, 1.0, size=(SIZE, SIZE)).astype(np.float32)
    col += pores[:, :, None] * 1.4
    albedo = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB")

    # 高度场：主轮廓 + 细木纹起伏（法线由高度梯度算）
    height = profile * 0.95 + grain_shift * 0.035 + pores * 0.004
    # 中心差分（环绕边界，保持无缝平铺）
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    strength = 11.5
    nx = -gx * strength
    ny = gy * strength
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    nrm = np.stack([(nx * 0.5 + 0.5) * 255.0, (ny * 0.5 + 0.5) * 255.0,
                    (nz * 0.5 + 0.5) * 255.0], axis=2)
    normal = Image.fromarray(np.clip(nrm, 0, 255).astype(np.uint8), "RGB")

    # 统计：反照率亮区均值、法线偏转幅度，便于报告引用
    stats = {
        "albedo_mean_rgb": np.asarray(albedo, np.float32).reshape(-1, 3).mean(0).round(1).tolist(),
        "albedo_p95_luma": float(np.percentile(np.asarray(albedo, np.float32).mean(2), 95)),
        "normal_nx_span": float(nx.min()), "normal_nx_max": float(nx.max()),
    }
    return albedo, normal, stats


def md5_file(path):
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest().upper()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-deploy", action="store_true")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)

    albedo, normal, stats = make_panel()
    albedo.save(os.path.join(OUT_DIR, "walnut_fluted_albedo.png"))
    normal.save(os.path.join(OUT_DIR, "walnut_fluted_normal.png"))

    # 平铺 2×2 验证上下无缝：拼一张 1024×1024 缩略图
    tile = Image.new("RGB", (SIZE * 2, SIZE * 2))
    for j in range(2):
        for i in range(2):
            tile.paste(albedo, (i * SIZE, j * SIZE))
    tile.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT_DIR, "walnut_fluted_tile2x2.jpg"), quality=92)

    out_vtf = os.path.join(OUT_DIR, f"{name}.vtf")
    out_nrm = os.path.join(OUT_DIR, f"{name}_normal.vtf")
    out_vmt = os.path.join(OUT_DIR, f"{name}.vmt")
    write_vtf_bgr(out_vtf, albedo, normal=False)
    write_vtf_bgr(out_nrm, normal, normal=True)
    with open(out_vmt, "w", encoding="ascii", newline="\n") as f:
        f.write(VMT)
    print("stats:", stats)
    print(f"albedo MD5={md5_file(out_vtf)} normal MD5={md5_file(out_nrm)}")
    print("预览：", os.path.join(OUT_DIR, "walnut_fluted_tile2x2.jpg"))

    if args.no_deploy:
        print("no-deploy：仅诊断目录，不写仓库/游戏目录")
        return

    for dst_dir in (REPO_MAT, GAME_MAT):
        os.makedirs(dst_dir, exist_ok=True)
        for src, fn in ((out_vtf, f"{name}.vtf"), (out_nrm, f"{name}_normal.vtf"), (out_vmt, f"{name}.vmt")):
            with open(src, "rb") as fi, open(os.path.join(dst_dir, fn), "wb") as fo:
                fo.write(fi.read())
    print(f"已部署到 {REPO_MAT} 与 {GAME_MAT}")


if __name__ == "__main__":
    main()