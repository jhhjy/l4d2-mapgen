# -*- coding: utf-8 -*-
# 【R619-M5 城市立面材质 M-P0 升级】程序化重做 9 组城市立面/玻璃/大堂木饰面材质（全中文注释）
#
# 审计依据（D:\L4D2_Work\_r619_city_mat\facade_preview\facade_stats_before.json）：
#   - R565/R605 旧立面贴图普遍不四方无缝：tower_clad 接缝比 14x、facade_concrete 7x、
#     brick 22x、roof/ metal_panel / shopfront 上下接缝比 80~240x，塔楼与裙房多次平铺会出现硬缝；
#   - tower_clad 亮度仅 42.9、std 3.6，整面像黑片；metal_panel std 12 但表面砂砾噪杂；
#   - brick 旧砖缝行距 52px 不能整除 1024（19.7 行），循环处必有断缝；
#   - curtain_glass 为 RGBA8888 真透明（均值 RGB 26/42/65，alpha 111），但 RGB 几乎纯色平涂；
#   - walnut_fluted 只有 512，胡桃木格栅近景细节偏少。
#
# 本脚本统一做法：
#   1) 全部采用周期 FFT / 带通噪声与整数分格坐标（砖 7×20、混凝土 4×4、金属板 2×2、
#      立缝屋面 7 道、门厅竖板 7 条、胡桃木 32 道），从数学上保证四方无缝；
#   2) 法线由周期高度场差分生成（DirectX 约定 G 向下，带 VTFFlags.NORMAL，BGR888+10 mip）；
#   3) 反照率统一加受光倒角、雨痕、氧化/污渍与细颗粒，但均值贴近旧值（避免夜景曝光门禁漂移）；
#   4) 保留现有 VMT 的 $envmap 配置（R613 已编译注册，不可在 loose 阶段新增 envmap 材质）；
#      仅 roof 按 R611 分级口径把 phong 从 18/0.15 收至 32/0.12 并补克制 envmaptint；
#   5) curtain_glass 保持 RGBA8888 + EIGHTBITALPHA 真透明，均值 alpha 与旧版接近。
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from srctools.vtf import VTF, VTFFlags, ImageFormats

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
from hq_r565_to_vtf import write_vtf  # 复用已验证的 BGR888+完整 mip 写法

GAME_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map")
REPO_MAT = REPO / "materials" / "coord2map"
REPORTS = REPO / "reports"
PREVIEW = Path(r"D:\L4D2_Work\_r619_city_mat\facade_preview")
S = 1024  # 统一 1024：立面近景（1~3m）仍保有金属拉丝/砖面颗粒/混凝土气孔细节

# 9 组材质：7 组立面结构 + 门窗玻璃 + 大堂胡桃木格栅
NAMES = ["tower_clad", "facade_concrete", "brick", "roof", "shopfront",
         "metal_panel", "frame_alu", "curtain_glass", "walnut_fluted"]

# VMT 模板：保持 R611 参数；只有 roof 的 phong/envmap 按 R611 分级补收敛
VMT_TPL = {
    "tower_clad": (
        '"LightmappedGeneric"\n{\n'
        '\t// 【R619-M5】深炭灰阳极氧化铝幕墙板：2×2 大板 + 倒角缝 + 竖向细拉丝（周期无缝）\n'
        '\t"$basetexture" "coord2map/tower_clad"\n'
        '\t"$bumpmap" "coord2map/tower_clad_n"\n'
        '\t"$surfaceprop" "metal"\n'
        '\t"$phong" "1"\n'
        '\t"$phongexponent" "48"\n'
        '\t"$phongboost" "0.12"\n'
        '\t"$phongtint" "[0.46 0.5 0.58]"\n'
        '\t"$phongfresnelranges" "[0.05 0.2 0.5]"\n'
        '\t"$envmap" "env_cubemap"\n'
        '\t"$envmaptint" "[0.06 0.07 0.09]"\n'
        '\t"%keywords" "l4d2,city,facade"\n}\n'
    ),
    "facade_concrete": (
        '"LightmappedGeneric"\n{\n'
        '\t// 【R619-M5】清水混凝土预制挂板：4×4 板 + 倒角拼缝 + 对拉螺栓孔 + 竖向雨痕（周期无缝）\n'
        '\t"$basetexture" "coord2map/facade_concrete"\n'
        '\t"$bumpmap" "coord2map/facade_concrete_n"\n'
        '\t"$surfaceprop" "concrete"\n'
        '\t"$phong" "1"\n'
        '\t"$phongexponent" "10"\n'
        '\t"$phongboost" "0.08"\n'
        '\t"$phongtint" "[0.6 0.6 0.6]"\n'
        '\t"$phongfresnelranges" "[0.05 0.2 0.5]"\n'
        '\t"%keywords" "l4d2,city,facade"\n}\n'
    ),
    "brick": (
        '"LightmappedGeneric"\n{\n'
        '\t// 【R619-M5】红褐烧结砖：7×20 周期错缝砌筑 + 随机窑变色砖 + 凹灰缝 + 水渍/泛碱（周期无缝）\n'
        '\t"$basetexture" "coord2map/brick"\n'
        '\t"$bumpmap" "coord2map/brick_n"\n'
        '\t"$surfaceprop" "brick"\n'
        '\t"$phong" "1"\n'
        '\t"$phongexponent" "8"\n'
        '\t"$phongboost" "0.08"\n'
        '\t"$phongtint" "[0.62 0.62 0.62]"\n'
        '\t"$phongfresnelranges" "[0.05 0.2 0.5]"\n'
        '\t"%keywords" "l4d2,city,facade"\n}\n'
    ),
    "roof": (
        '"LightmappedGeneric"\n{\n'
        '\t// 【R619-M5】立缝金属屋面：7 道凸肋 + 板面波纹 + 克制雨痕/锈点；R611 分级收高光（周期无缝）\n'
        '\t"$basetexture" "coord2map/roof"\n'
        '\t"$bumpmap" "coord2map/roof_n"\n'
        '\t"$surfaceprop" "metal"\n'
        '\t"$phong" "1"\n'
        '\t"$phongexponent" "32"\n'
        '\t"$phongboost" "0.12"\n'
        '\t"$phongtint" "[0.5 0.52 0.55]"\n'
        '\t"$phongfresnelranges" "[0.05 0.2 0.5]"\n'
        '\t"$envmap" "env_cubemap"\n'
        '\t"$envmaptint" "[0.07 0.08 0.10]"\n'
        '\t"%keywords" "l4d2,city,facade"\n}\n'
    ),
    "shopfront": (
        '"LightmappedGeneric"\n{\n'
        '\t// 【R619-M5】门厅/裙房暖灰古铜金属包边：7 条竖向板 + 倒角压边 + 细雨痕（周期无缝）\n'
        '\t"$basetexture" "coord2map/shopfront"\n'
        '\t"$bumpmap" "coord2map/shopfront_n"\n'
        '\t"$surfaceprop" "metal"\n'
        '\t"$phong" "1"\n'
        '\t"$phongexponent" "48"\n'
        '\t"$phongboost" "0.08"\n'
        '\t"$phongtint" "[0.46 0.48 0.5]"\n'
        '\t"$phongfresnelranges" "[0.05 0.2 0.5]"\n'
        '\t"$envmap" "env_cubemap"\n'
        '\t"$envmaptint" "[0.06 0.06 0.07]"\n'
        '\t"%keywords" "l4d2,city,facade"\n}\n'
    ),
    "metal_panel": (
        '"LightmappedGeneric"\n{\n'
        '\t// 【R619-M5】拉丝铝复合板：2×2 大板 + 竖向拉丝 + 倒角缝/暗藏铆钉（周期无缝）\n'
        '\t"$basetexture" "coord2map/metal_panel"\n'
        '\t"$bumpmap" "coord2map/metal_panel_n"\n'
        '\t"$surfaceprop" "metal"\n'
        '\t"$phong" "1"\n'
        '\t"$phongexponent" "56"\n'
        '\t"$phongboost" "0.10"\n'
        '\t"$phongtint" "[0.55 0.57 0.6]"\n'
        '\t"$phongfresnelranges" "[0.05 0.2 0.5]"\n'
        '\t"$envmap" "env_cubemap"\n'
        '\t"$envmaptint" "[0.06 0.07 0.08]"\n'
        '\t"%keywords" "l4d2,city,facade"\n}\n'
    ),
    "frame_alu": (
        '"LightmappedGeneric"\n{\n'
        '\t// 【R619-M5】深灰喷砂阳极氧化铝框：细砂纹 + 竖向挤压细线 + 极轻划痕（周期无缝）\n'
        '\t"$basetexture" "coord2map/frame_alu"\n'
        '\t"$bumpmap" "coord2map/frame_alu_n"\n'
        '\t"$surfaceprop" "metal"\n'
        '\t"$phong" "1"\n'
        '\t"$phongexponent" "64"\n'
        '\t"$phongboost" "0.12"\n'
        '\t"$phongtint" "[0.5 0.52 0.55]"\n'
        '\t"$phongfresnelranges" "[0.05 0.2 0.5]"\n'
        '\t"$envmap" "env_cubemap"\n'
        '\t"$envmaptint" "[0.08 0.09 0.10]"\n'
        '\t"%keywords" "l4d2,city,facade"\n}\n'
    ),
    "curtain_glass": (
        '"LightmappedGeneric"\n{\n'
        '\t// 【R619-M5】真透明玻璃幕墙：RGBA8888+8bit alpha；周期无缝深蓝灰底 + 细颗粒微纹理 + 竖向细水痕（零大尺度图案，高层平铺不重复）\n'
        '\t"$basetexture" "coord2map/curtain_glass"\n'
        '\t"$surfaceprop" "glass"\n'
        '\t"$translucent" "1"\n'
        '\t"$nocull" "1"\n'
        '\t"$phong" "1"\n'
        '\t"$phongexponent" "160"\n'
        '\t"$phongboost" "0.85"\n'
        '\t"$phongtint" "[0.62 0.72 0.82]"\n'
        '\t"$phongfresnelranges" "[0.08 0.28 0.75]"\n'
        '\t"$envmap" "env_cubemap"\n'
        '\t"$envmapsaturation" "0.65"\n'
        '\t"$envmaptint" "[0.34 0.43 0.55]"\n'
        '\t"$envmapcontrast" "0.75"\n'
        '\t"%keywords" "l4d2,city,glass"\n}\n'
    ),
    "walnut_fluted": (
        '"LightmappedGeneric"\n{\n'
        '\t// 【R619-M5】1024 胡桃木竖向 32 道圆棱格栅：逐道板色差 + 年轮木纹 + 细棕眼（周期无缝）\n'
        '\t"$basetexture" "coord2map/walnut_fluted"\n'
        '\t"$bumpmap" "coord2map/walnut_fluted_normal"\n'
        '\t"$surfaceprop" "wood"\n'
        '\t"$phong" "1"\n'
        '\t"$phongexponent" "34"\n'
        '\t"$phongboost" "0.12"\n'
        '\t"$phongtint" "[0.62 0.48 0.36]"\n'
        '\t"$phongfresnelranges" "[0.05 0.22 0.55]"\n'
        '\t"%keywords" "l4d2,city,facade"\n}\n'
    ),
}


# ---------------------------------------------------------------------------
# 通用数学与周期纹理工具
# ---------------------------------------------------------------------------
def smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    """平滑阈值过渡，用于倒角/接缝/孔的软边，避免硬切锯齿。"""
    t = np.clip((x - e0) / max(1e-6, (e1 - e0)), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def fft_noise(seed: int, beta: float = 1.6, lo: float = 0.0, hi: float | None = None) -> np.ndarray:
    """周期频谱噪声（零均值单位方差）；天然四方无缝，用于大面云斑/氧化/潮湿。"""
    rng = np.random.default_rng(seed)
    white = rng.standard_normal((S, S)).astype(np.float64)
    freqs = np.fft.fftfreq(S)
    fx, fy = np.meshgrid(freqs, freqs)
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1.0
    amp = 1.0 / np.power(f, beta)
    if lo > 0:
        amp *= 1.0 - np.exp(-(f / lo) ** 4)
    if hi:
        amp *= np.exp(-(f / hi) ** 4)
    amp[0, 0] = 0.0
    out = np.fft.ifft2(np.fft.fft2(white) * amp).real
    out -= out.mean()
    return (out / (out.std() + 1e-9)).astype(np.float32)


def gauss_noise(seed: int, sx: float, sy: float) -> np.ndarray:
    """高斯带通周期噪声；sx/sy 是像素尺度，竖向拉丝用 sx 小、sy 大。"""
    rng = np.random.default_rng(seed)
    white = rng.standard_normal((S, S)).astype(np.float64)
    fx = np.fft.fftfreq(S)[None, :]
    fy = np.fft.fftfreq(S)[:, None]
    amp = np.exp(-2.0 * (np.pi ** 2) * ((sx * fx) ** 2 + (sy * fy) ** 2))
    amp[0, 0] = 0.0
    out = np.fft.ifft2(np.fft.fft2(white) * amp).real
    out -= out.mean()
    return (out / (out.std() + 1e-9)).astype(np.float32)


def normal_map(height: np.ndarray, strength: float) -> Image.Image:
    """周期高度场 → 切线法线（DirectX G 向下，与 R565/R605 口径一致），环绕差分无接缝。"""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    nx = -dx * strength
    ny = dy * strength
    nz = np.ones_like(nx)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([nx * inv, ny * inv, nz * inv], axis=-1)
    u8 = np.clip((rgb * 0.5 + 0.5) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return Image.fromarray(u8, "RGB")


def shade_delta(height: np.ndarray, k: float = 4.0, k2: float = 1.5) -> np.ndarray:
    """按高度场左/上受光烘焙轻微明暗（只用于反照率，让倒角与凸肋在平光下也读得出来）。"""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    return np.clip(1.0 + dx * k + dy * k2, 0.72, 1.22).astype(np.float32)


def resize_to_mean(rgb: np.ndarray, target_luma: float) -> np.ndarray:
    """按 0.299/0.587/0.114 亮度均值线性回标，保证换材质不把夜景曝光带偏。"""
    lum = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    gain = target_luma / max(1e-6, float(lum.mean()))
    return rgb * gain


def to_img(rgb: np.ndarray) -> Image.Image:
    """浮点 RGB 转 PIL，统一夹取 0~255。"""
    return Image.fromarray(np.clip(rgb + 0.5, 0, 255).astype(np.uint8), "RGB")


def write_rgba_vtf(path: Path, rgba: np.ndarray) -> None:
    """写 RGBA8888 + EIGHTBITALPHA 真透明 VTF（与旧 curtain_glass 头口径一致）。"""
    img = Image.fromarray(np.clip(rgba + 0.5, 0, 255).astype(np.uint8), "RGBA")
    vtf = VTF(S, S, version=(7, 4), fmt=ImageFormats.RGBA8888, bump_scale=1.0)
    vtf.flags |= VTFFlags.EIGHTBITALPHA
    frame = vtf.get()
    frame.copy_from(img.tobytes(), ImageFormats.RGBA8888)
    vtf.compute_mipmaps()
    with open(path, "wb") as fh:
        vtf.save(fh)


# ---------------------------------------------------------------------------
# 1) tower_clad：深炭灰阳极氧化铝幕墙大板 2×2
# ---------------------------------------------------------------------------
def make_tower_clad():
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u, v = xx / S, yy / S
    cell = S // 2  # 2×2 大板，每块 512px
    lx, ly = xx % cell, yy % cell
    dxe = np.minimum(lx, cell - 1 - lx)
    dye = np.minimum(ly, cell - 1 - ly)
    edge = np.minimum(dxe, dye)
    face = smoothstep(2.0, 8.5, edge)           # 0=缝，1=板面
    chamfer = smoothstep(2.0, 14.0, edge)       # 更宽的倒角斜坡
    # 每块板独立微差（阳极氧化批次/受光差异，±2.5%）
    rng = np.random.default_rng(61901)
    tone = rng.uniform(0.975, 1.025, (2, 2)).astype(np.float32)
    tone_map = tone[(yy // cell).astype(int) % 2, (xx // cell).astype(int) % 2]
    # 竖向细拉丝 + 轻雨痕 + 大面云斑
    brush = gauss_noise(61902, 1.4, 90.0)
    rain = gauss_noise(61903, 10.0, 170.0)
    cloud = fft_noise(61904, 1.8, 0.0, 12.0)
    # 板面微拱 + 深缝 + 倒角；高度场用于法线与受光
    height = 0.55 * face + 0.10 * chamfer + 0.018 * brush + 0.010 * cloud
    # 暗藏安装缝：缝底压深，靠左/上倒角提亮
    seam = 1.0 - smoothstep(0.0, 4.0, edge)
    base = np.array([49.0, 53.0, 59.0], np.float32)
    rgb = np.empty((S, S, 3), np.float32)
    rgb[:] = base
    rgb *= tone_map[..., None]
    rgb *= (1.0 + 0.060 * brush + 0.050 * rain + 0.034 * cloud)[..., None]
    # 倒角受光：edge 小的区域提亮/压暗，缝底 0.5 压深
    rgb *= shade_delta(height, k=5.0, k2=2.0)[..., None]
    rgb *= (1.0 - 0.52 * seam)[..., None]
    # 极细边高光（阳极氧化棱边）
    rim = (1.0 - smoothstep(3.0, 8.0, edge)) * smoothstep(0.5, 3.5, edge)
    rgb += rim[..., None] * np.array([26.0, 29.0, 34.0], np.float32)
    rgb = resize_to_mean(rgb, 51.5)
    normal = normal_map(height, 7.0)
    return to_img(rgb), normal


# ---------------------------------------------------------------------------
# 2) facade_concrete：清水混凝土预制挂板 4×4（倒角缝 + 对拉孔 + 雨痕）
# ---------------------------------------------------------------------------
def make_facade_concrete():
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    cell = S // 4  # 4×4 预制板，每块 256px
    lx, ly = xx % cell, yy % cell
    dxe = np.minimum(lx, cell - 1 - lx)
    dye = np.minimum(ly, cell - 1 - ly)
    edge = np.minimum(dxe, dye)
    face = smoothstep(1.8, 7.5, edge)
    chamfer = smoothstep(1.8, 15.0, edge)
    # 每块板微差与轻微色温偏移（±3%，避免机械复制）
    rng = np.random.default_rng(61911)
    tone = rng.uniform(0.965, 1.035, (4, 4)).astype(np.float32)
    tone_map = tone[(yy // cell).astype(int) % 4, (xx // cell).astype(int) % 4]
    # 细骨料砂粒、云斑、竖向雨痕
    grain = gauss_noise(61912, 0.9, 0.9)
    cloud = fft_noise(61913, 1.7, 0.0, 10.0)
    rain = gauss_noise(61914, 7.0, 180.0)
    streak = gauss_noise(61915, 3.0, 240.0)
    # 对拉螺栓孔：每块板四角内缩 54px，孔半径 5px，深色锥孔+微弱外环
    holes = np.zeros((S, S), np.float32)
    rings = np.zeros((S, S), np.float32)
    for hx in (54.0, cell - 54.0):
        for hy in (54.0, cell - 54.0):
            d = np.sqrt((lx - hx) ** 2 + (ly - hy) ** 2)
            holes = np.maximum(holes, 1.0 - smoothstep(2.5, 5.5, d))
            rings = np.maximum(rings, (1.0 - smoothstep(5.0, 9.0, d)) * smoothstep(5.0, 7.0, d) * 0.5)
    height = 0.55 * face + 0.08 * chamfer + 0.012 * cloud + 0.010 * grain - 0.16 * holes
    seam = 1.0 - smoothstep(0.0, 3.5, edge)
    base = np.array([143.0, 141.0, 134.0], np.float32)
    rgb = np.empty((S, S, 3), np.float32)
    rgb[:] = base
    rgb *= tone_map[..., None]
    rgb *= (1.0 + 0.030 * grain + 0.045 * cloud + 0.045 * rain + 0.028 * streak)[..., None]
    # 轻微暖冷变化：云斑处略偏暖，雨痕处略冷
    rgb[..., 0] *= 1.0 + 0.015 * cloud - 0.010 * rain
    rgb[..., 2] *= 1.0 - 0.012 * cloud + 0.012 * rain
    rgb *= shade_delta(height, k=4.5, k2=1.8)[..., None]
    rgb *= (1.0 - 0.40 * seam)[..., None]
    # 孔内压深 + 孔下缘/右缘微亮（混凝土倒角）
    rgb *= (1.0 - 0.62 * holes)[..., None]
    rgb += (rings * (1.0 - holes))[..., None] * np.array([11.0, 11.0, 10.0], np.float32)
    rgb = resize_to_mean(rgb, 142.0)
    normal = normal_map(height, 4.8)
    return to_img(rgb), normal


# ---------------------------------------------------------------------------
# 3) brick：红褐烧结砖 7×20 周期错缝砌筑
# ---------------------------------------------------------------------------
def make_brick():
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    rows, cols = 20, 7
    v = yy / S * rows
    row = np.floor(v).astype(int) % rows
    fy = v - np.floor(v)
    u = xx / S * cols + 0.5 * (row % 2)
    col = np.floor(u).astype(int) % cols
    fx = u - np.floor(u)
    # 单块砖尺寸（含 8px 灰缝）：横向 ~146px，竖向 ~51px → 约 2.8:1，贴近真实粘土砖
    dx_px = np.minimum(fx, 1.0 - fx) * (S / cols)
    dy_px = np.minimum(fy, 1.0 - fy) * (S / rows)
    joint = 4.0
    face = smoothstep(joint - 1.0, joint + 5.5, dx_px) * smoothstep(joint - 1.0, joint + 5.5, dy_px)
    # 每行 7 块随机窑变色：红褐为主，少量浅棕/深褐/米色旧砖
    rng = np.random.default_rng(61921)
    palette = np.array([
        [164, 98, 80], [152, 88, 72], [172, 110, 92], [138, 82, 68],
        [158, 104, 86], [180, 124, 102], [128, 76, 62], [198, 170, 138],
    ], np.float32)
    weights = np.array([0.20, 0.18, 0.16, 0.12, 0.14, 0.09, 0.07, 0.04])
    idx = rng.choice(len(palette), size=(rows, cols), p=weights / weights.sum())
    brick_cols = palette[idx]  # (rows, cols, 3)
    brick_cols *= rng.uniform(0.92, 1.08, (rows, cols, 1)).astype(np.float32)
    # 略微降饱和 8%（旧版雨夜观感偏灰褐；保留砖红但避免暖灯下过橙）
    b_lum = brick_cols @ np.array([0.299, 0.587, 0.114], np.float32)
    brick_cols = brick_cols * 0.92 + b_lum[..., None] * 0.08
    rgb = brick_cols[row, col].copy()
    # 灰缝：暖灰砂浆 + 细砂噪点
    mortar_n = gauss_noise(61922, 1.1, 1.1)
    mortar_col = np.array([122.0, 116.0, 106.0], np.float32)
    mortar = mortar_col[None, None, :] * (1.0 + 0.055 * mortar_n)[..., None]
    # 砖面微纹理：粗糙面砂粒 + 多尺度烧制色斑
    surf_n = gauss_noise(61923, 0.9, 0.9)
    blotch = fft_noise(61924, 1.5, 0.0, 28.0)
    fine_pits = gauss_noise(61925, 2.0, 2.0)
    rgb = rgb * (1.0 + 0.045 * surf_n + 0.060 * blotch + 0.020 * fine_pits)[..., None]
    rgb = rgb * face[..., None] + mortar * (1.0 - face[..., None])
    # 灰缝凹槽阴影 + 砖边倒角受光
    edge_hi = face * (1.0 - smoothstep(joint, joint + 7.0, dx_px)) * (fx < 0.5)
    edge_top = face * (1.0 - smoothstep(joint, joint + 7.0, dy_px)) * (fy < 0.5)
    rgb += (edge_hi + edge_top)[..., None] * np.array([16.0, 14.0, 12.0], np.float32)
    # 竖向雨痕/烟尘（整墙跨砖连续）与局部泛碱白霜
    weather = gauss_noise(61926, 12.0, 190.0)
    soot = fft_noise(61927, 1.7, 0.0, 8.0)
    salt = np.clip(fft_noise(61928, 1.4, 0.0, 40.0) - 0.85, 0.0, 1.6) * 0.14
    rgb *= (1.0 + 0.035 * weather + 0.030 * soot)[..., None]
    rgb += salt[..., None] * face[..., None] * np.array([40.0, 39.0, 36.0], np.float32)
    # 每块砖轻微凹凸（±0.025 高度），配合灰缝下凹
    bump = rng.uniform(-0.025, 0.025, (rows, cols)).astype(np.float32)[row, col]
    height = 0.10 + 0.62 * face + bump * face + 0.035 * surf_n * face + 0.018 * fine_pits * face
    height += 0.020 * (edge_hi + edge_top)
    rgb = resize_to_mean(rgb, 118.0)
    normal = normal_map(height, 4.2)
    return to_img(rgb), normal


# ---------------------------------------------------------------------------
# 4) roof：立缝金属屋面 7 道凸肋（板面波纹 + 氧化/雨痕 + 少量锈点）
# ---------------------------------------------------------------------------
def make_roof():
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u, v = xx / S, yy / S
    seams = 7
    s = u * seams
    panel = np.floor(s).astype(int) % seams
    fx = s - np.floor(s)
    # 距最近立缝中心的像素距离（缝在每块板两条边上 → fx=0/1）
    dist = np.minimum(fx, 1.0 - fx) * (S / seams)
    rib = 1.0 - smoothstep(3.0, 10.5, dist)      # 凸肋顶宽约 21px
    rib_base = 1.0 - smoothstep(6.0, 22.0, dist) # 肋脚斜坡
    # 板面轻微油罐鼓包（broad）+ 竖向拉丝 + 雨痕/氧化
    oilcan = gauss_noise(61931, 46.0, 120.0)
    broad = fft_noise(61932, 1.7, 0.0, 9.0)
    brush = gauss_noise(61933, 1.3, 95.0)
    rain = gauss_noise(61934, 8.0, 230.0)
    patina = gauss_noise(61935, 18.0, 140.0)
    rng = np.random.default_rng(61936)
    panel_tone = rng.uniform(0.955, 1.045, seams).astype(np.float32)[panel]
    height = (0.16 + 0.10 * np.cos(2.0 * np.pi * fx)
              + 0.62 * rib + 0.16 * rib_base
              + 0.030 * oilcan + 0.022 * broad + 0.012 * brush + 0.010 * rain)
    # 立缝受光烘焙：肋左侧/顶部亮、右侧压暗
    base = np.array([86.0, 89.0, 94.0], np.float32)
    rgb = np.empty((S, S, 3), np.float32)
    rgb[:] = base
    rgb *= panel_tone[..., None]
    rgb *= (1.0 + 0.045 * brush + 0.050 * rain + 0.030 * patina + 0.025 * broad)[..., None]
    rgb[..., 0] *= 1.0 + 0.012 * patina
    rgb[..., 2] *= 1.0 - 0.010 * patina
    rgb *= shade_delta(height, k=6.5, k2=2.0)[..., None]
    # 肋顶微亮棱线（立缝折边金属高光）
    ridge = smoothstep(0.55, 0.95, rib) * smoothstep(0.98, 0.72, rib)
    rgb += ridge[..., None] * np.array([18.0, 19.0, 21.0], np.float32)
    # 克制锈点：集中在立缝肋脚及少量板面，细碎暗红褐点，不做大块锈斑
    rust_seed = gauss_noise(61937, 1.3, 1.3)
    rust_zone = np.clip(rib_base * 0.85 + np.clip(fft_noise(61938, 1.5, 0.0, 30.0), 0.0, 1.0) * 0.55, 0.0, 1.3)
    rust_mask = np.clip((rust_seed * rust_zone - 1.55) * 1.6, 0.0, 1.0)
    rust_col = np.array([112.0, 77.0, 58.0], np.float32)
    rgb = rgb * (1.0 - 0.65 * rust_mask[..., None]) + rust_col[None, None, :] * (0.65 * rust_mask[..., None])
    rgb = resize_to_mean(rgb, 86.0)
    normal = normal_map(height, 9.0)
    return to_img(rgb), normal


# ---------------------------------------------------------------------------
# 5) shopfront：暖灰古铜金属包边竖板 7 条
# ---------------------------------------------------------------------------
def make_shopfront():
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u, v = xx / S, yy / S
    panels = 7
    s = u * panels
    panel = np.floor(s).astype(int) % panels
    fx = s - np.floor(s)
    dist = np.minimum(fx, 1.0 - fx) * (S / panels)
    face = smoothstep(2.0, 8.0, dist)
    chamfer = smoothstep(2.0, 16.0, dist)
    # 竖向拉丝古铜板：每块微差 + 长雨痕 + 细砂纹
    rng = np.random.default_rng(61941)
    panel_tone = rng.uniform(0.955, 1.045, panels).astype(np.float32)[panel]
    brush = gauss_noise(61942, 1.5, 80.0)
    grain = gauss_noise(61943, 1.0, 1.0)
    rain = gauss_noise(61944, 11.0, 185.0)
    cloud = fft_noise(61945, 1.8, 0.0, 12.0)
    convex = 0.10 * np.sin(np.pi * fx)
    height = 0.35 * face + 0.18 * convex + 0.08 * chamfer + 0.014 * brush + 0.008 * grain + 0.010 * cloud
    seam = 1.0 - smoothstep(0.0, 3.2, dist)
    base = np.array([86.0, 80.0, 72.0], np.float32)
    rgb = np.empty((S, S, 3), np.float32)
    rgb[:] = base
    rgb *= panel_tone[..., None]
    rgb *= (1.0 + 0.050 * brush + 0.025 * grain + 0.045 * rain + 0.030 * cloud)[..., None]
    # 轻微暖色雨痕（铜/古铜雨水流挂）
    rgb[..., 0] *= 1.0 + 0.010 * rain
    rgb[..., 2] *= 1.0 - 0.012 * rain
    rgb *= shade_delta(height, k=5.0, k2=1.8)[..., None]
    rgb *= (1.0 - 0.55 * seam)[..., None]
    rim = (1.0 - smoothstep(3.0, 8.0, dist)) * smoothstep(0.4, 3.2, dist)
    rgb += rim[..., None] * np.array([22.0, 21.0, 19.0], np.float32)
    rgb = resize_to_mean(rgb, 78.0)
    normal = normal_map(height, 5.2)
    return to_img(rgb), normal


# ---------------------------------------------------------------------------
# 6) metal_panel：拉丝铝复合板 2×2
# ---------------------------------------------------------------------------
def make_metal_panel():
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u, v = xx / S, yy / S
    cell = S // 2
    lx, ly = xx % cell, yy % cell
    dxe = np.minimum(lx, cell - 1 - lx)
    dye = np.minimum(ly, cell - 1 - ly)
    edge = np.minimum(dxe, dye)
    face = smoothstep(1.8, 7.5, edge)
    chamfer = smoothstep(1.8, 15.0, edge)
    rng = np.random.default_rng(61951)
    tone = rng.uniform(0.975, 1.025, (2, 2)).astype(np.float32)
    tone_map = tone[(yy // cell).astype(int) % 2, (xx // cell).astype(int) % 2]
    # 竖向细拉丝：sx 小、sy 大；与轻雨痕/阳极氧化云斑叠加
    brush = gauss_noise(61952, 1.25, 95.0)
    rain = gauss_noise(61953, 12.0, 180.0)
    cloud = fft_noise(61954, 1.8, 0.0, 11.0)
    grain = gauss_noise(61955, 0.8, 0.8)
    # 4 颗暗藏铆钉/自攻钉（每块板四角内缩 44px，半径 3.5px）
    dimples = np.zeros((S, S), np.float32)
    for hx in (44.0, cell - 44.0):
        for hy in (44.0, cell - 44.0):
            d = np.sqrt((lx - hx) ** 2 + (ly - hy) ** 2)
            dimples = np.maximum(dimples, 1.0 - smoothstep(1.5, 4.0, d))
    # 轻微对角线高光带（阳极氧化板宽幅反光，不是贴图噪点）
    sheen = 0.5 + 0.5 * np.cos(2.0 * np.pi * (u * 2.0 + v * 1.0) + 0.6)
    height = 0.50 * face + 0.08 * chamfer + 0.012 * brush + 0.010 * grain + 0.010 * cloud - 0.08 * dimples
    seam = 1.0 - smoothstep(0.0, 3.2, edge)
    base = np.array([151.0, 154.0, 159.0], np.float32)
    rgb = np.empty((S, S, 3), np.float32)
    rgb[:] = base
    rgb *= tone_map[..., None]
    rgb *= (1.0 + 0.042 * brush + 0.016 * grain + 0.030 * rain + 0.022 * cloud + 0.030 * (sheen - 0.5))[..., None]
    rgb *= shade_delta(height, k=5.5, k2=2.0)[..., None]
    rgb *= (1.0 - 0.58 * seam)[..., None]
    rgb *= (1.0 - 0.42 * dimples)[..., None]
    rim = (1.0 - smoothstep(3.0, 8.0, edge)) * smoothstep(0.4, 3.4, edge)
    rgb += rim[..., None] * np.array([22.0, 23.0, 25.0], np.float32)
    rgb = resize_to_mean(rgb, 147.5)
    normal = normal_map(height, 5.0)
    return to_img(rgb), normal


# ---------------------------------------------------------------------------
# 7) frame_alu：深灰喷砂阳极氧化铝框细纹
# ---------------------------------------------------------------------------
def make_frame_alu():
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u, v = xx / S, yy / S
    # 极细 Powder-coat 砂纹 + 挤压竖向细线 + 轻划痕 + 微弱云斑
    grit = gauss_noise(61961, 0.75, 0.75)
    fine_grain = gauss_noise(61962, 1.5, 1.5)
    extrude = gauss_noise(61963, 1.1, 70.0)
    cloud = fft_noise(61964, 1.8, 0.0, 14.0)
    scratch_field = gauss_noise(61965, 1.2, 26.0)
    scratches = np.clip((scratch_field - 1.9) * 0.35, 0.0, 1.0)
    # 高度场很平缓（喷涂铝框不该有夸张凹凸），只保留细砂与极浅挤压纹
    height = 0.020 * grit + 0.015 * fine_grain + 0.012 * extrude + 0.008 * cloud
    base = np.array([89.0, 92.0, 97.0], np.float32)
    rgb = np.empty((S, S, 3), np.float32)
    rgb[:] = base
    rgb *= (1.0 + 0.030 * grit + 0.024 * fine_grain + 0.018 * extrude + 0.022 * cloud)[..., None]
    rgb += scratches[..., None] * np.array([17.0, 17.0, 18.0], np.float32)
    # 轻微竖向拉丝受光
    rgb *= (1.0 + 0.018 * (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 8.0)[..., None]
    rgb = resize_to_mean(rgb, 87.0)
    normal = normal_map(height, 1.5)
    return to_img(rgb), normal


# ---------------------------------------------------------------------------
# 8) curtain_glass：真透明玻璃幕墙（RGBA8888，纯周期细颗粒+细水痕，零大尺度图案）
# ---------------------------------------------------------------------------
def make_curtain_glass():
    # 迭代结论（v1–v4 实拍）：高层塔楼把 1024 贴图平铺很多次，低频云/斜带都会重复成“斜条纹/花格/斑块”。
    # v4 仅留极弱大面起伏仍在近景裁切可见斑驳，因此定版彻底取消低频结构，只做周期无缝细颗粒
    # （抗反射镀膜/微尘感）与竖向细水痕；远看与干净玻璃一致，不与环境反射打架，近看比旧版纯平涂有细节。
    streak = gauss_noise(61971, 1.5, 150.0)
    cloud = fft_noise(61972, 1.9, 0.0, 10.0)
    micro = gauss_noise(61973, 0.9, 0.9)
    # 深蓝灰玻璃底：均值贴近旧版 [26.3, 42.2, 65.0]
    base = np.array([24.0, 39.0, 61.0], np.float32)
    rgb = np.empty((S, S, 3), np.float32)
    rgb[:] = base
    rgb *= (1.0 + 0.012 * cloud + 0.022 * streak + 0.070 * micro)[..., None]
    # Alpha：旧版均值 111.3；细水痕略增不透明、微颗粒微扰，保持真透明
    alpha = 109.5 + 2.4 * streak + 2.0 * cloud + 1.8 * micro
    alpha = np.clip(alpha, 100.0, 124.0)
    rgb = np.clip(rgb, 0.0, 255.0)
    # 回标 RGB 均值接近旧版（按亮度 40.0），alpha 均值锁在 111 左右
    lum = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    rgb *= 40.0 / max(1e-6, float(lum.mean()))
    alpha *= 111.0 / max(1e-6, float(alpha.mean()))
    rgba = np.concatenate([np.clip(rgb, 0, 255), np.clip(alpha, 0, 255)[..., None]], axis=-1)
    return rgba, None


# ---------------------------------------------------------------------------
# 9) walnut_fluted：1024 胡桃木竖向 32 道圆棱格栅
# ---------------------------------------------------------------------------
def make_walnut_fluted():
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u, v = xx / S, yy / S
    flutes = 32
    s = u * flutes
    fi = np.floor(s).astype(int) % flutes
    fx = s - np.floor(s)               # 每道棱内 [0,1)
    t = fx - 0.5
    profile = np.clip(np.cos(np.pi * t), 0.0, 1.0) ** 0.62
    # 每道木棱独立相位与微差（同一块胡桃木开料不同纹理）
    rng = np.random.default_rng(61981)
    phi1 = rng.uniform(0, 2 * np.pi, flutes).astype(np.float32)[fi]
    phi2 = rng.uniform(0, 2 * np.pi, flutes).astype(np.float32)[fi]
    phi3 = rng.uniform(0, 2 * np.pi, flutes).astype(np.float32)[fi]
    tone = rng.uniform(0.94, 1.06, flutes).astype(np.float32)[fi]
    # 竖向年轮木纹：沿 v 低波数保证上下无缝；沿每道棱横向 3/7/11 个波纹
    grain = (0.52 * np.sin(2.0 * np.pi * (3.0 * fx + 1.0 * v) + phi1)
             + 0.31 * np.sin(2.0 * np.pi * (7.0 * fx + 2.0 * v) + phi2)
             + 0.21 * np.sin(2.0 * np.pi * (11.0 * fx + 3.0 * v) + phi3))
    # 细棕眼/导管孔：沿竖向拉长的微孔噪声 + 细纹
    pore_n = gauss_noise(61982, 0.9, 5.0)
    fiber = gauss_noise(61983, 1.4, 70.0)
    pores = np.clip((pore_n - 1.35) * 0.55, 0.0, 1.0)
    # 反照率：棱面受光 + 槽底压暗 + 逐道木色差
    light = 0.35 + 0.78 * profile + 0.075 * np.sin(np.pi * t) * profile
    base = np.array([104.0, 68.0, 43.0], np.float32)
    rgb = np.empty((S, S, 3), np.float32)
    rgb[:] = base
    rgb *= tone[..., None] * light[..., None]
    rgb *= (1.0 + 0.085 * grain + 0.045 * fiber + 0.020 * pore_n)[..., None]
    rgb[..., 0] *= 1.0 + 0.022 * grain
    rgb[..., 2] *= 1.0 - 0.020 * grain
    groove = np.clip(1.0 - profile * 2.2, 0.0, 1.0)
    rgb *= (1.0 - 0.36 * groove)[..., None]
    rgb *= (1.0 - 0.32 * pores)[..., None]
    # 高度场：半圆棱轮廓 + 年轮细纹 + 棕眼
    height = profile * 0.92 + 0.030 * grain + 0.014 * fiber - 0.020 * pores
    rgb = resize_to_mean(rgb, 67.0)
    normal = normal_map(height, 5.0)
    return to_img(rgb), normal


MAKERS = {
    "tower_clad": make_tower_clad,
    "facade_concrete": make_facade_concrete,
    "brick": make_brick,
    "roof": make_roof,
    "shopfront": make_shopfront,
    "metal_panel": make_metal_panel,
    "frame_alu": make_frame_alu,
    "curtain_glass": make_curtain_glass,
    "walnut_fluted": make_walnut_fluted,
}


def load_old_stats():
    """读取改前统计（若存在）用于生成对照表；不存在则返回空。"""
    p = PREVIEW / "facade_stats_before.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def make_after_sheet(pairs, out_path: Path, cols: int = 3, cell: int = 300):
    """生成改后 3×3 反照率总览拼板（带材质名标签）。"""
    items = [(nm, im) for nm, im, _ in pairs]
    r = (len(items) + cols - 1) // cols
    pad, label_h = 8, 26
    sheet = Image.new("RGB", (cols * (cell + pad) + pad, r * (cell + label_h + pad) + pad), (24, 24, 26))
    dr = ImageDraw.Draw(sheet)
    for i, (nm, im) in enumerate(items):
        x = pad + (i % cols) * (cell + pad)
        y = pad + (i // cols) * (cell + label_h + pad)
        sheet.paste(im.resize((cell, cell), Image.LANCZOS), (x, y))
        dr.text((x + 2, y + cell + 4), f"{nm} (R619-M5)", fill=(235, 235, 235))
    sheet.save(out_path, quality=92)


def main():
    ap = argparse.ArgumentParser(description="R619-M5 城市立面材质生成器")
    ap.add_argument("--only", default="", help="只生成指定材质，英文逗号分隔（调试用）")
    ap.add_argument("--no-deploy", action="store_true", help="只生成到临时目录，不写仓库/游戏")
    args = ap.parse_args()
    targets = [x.strip() for x in args.only.split(",") if x.strip()] if args.only else NAMES
    for nm in targets:
        if nm not in MAKERS:
            raise SystemExit(f"未知材质：{nm}")
    PREVIEW.mkdir(parents=True, exist_ok=True)
    old_stats = load_old_stats()
    stats = {"materials": {}, "note": "R619-M5 城市立面 9 组材质；法线均为 BGR888 NORMAL + 10 mip，curtain_glass 为 RGBA8888 EIGHTBITALPHA"}
    pairs = []
    for nm in targets:
        img, normal = MAKERS[nm]()
        is_rgba = nm == "curtain_glass"
        rec = {"width": S, "height": S, "rgba": is_rgba}
        arr = np.asarray(img, np.float32)
        rgb = arr[..., :3]
        lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
        rec["luma_mean"] = round(float(lum.mean()), 2)
        rec["luma_std"] = round(float(lum.std()), 2)
        rec["luma_p5"] = round(float(np.percentile(lum, 5)), 2)
        rec["luma_p95"] = round(float(np.percentile(lum, 95)), 2)
        rec["rgb_std"] = [round(float(rgb[..., i].std()), 2) for i in range(3)]
        if is_rgba:
            a = arr[..., 3]
            rec["alpha_mean"] = round(float(a.mean()), 2)
            rec["alpha_std"] = round(float(a.std()), 2)
            rec["alpha_p5_p95"] = [round(float(np.percentile(a, 5)), 2), round(float(np.percentile(a, 95)), 2)]
        # 改前对照：从审计 JSON 抄关键值，方便报告直接引用
        if nm in old_stats and not old_stats[nm].get("missing"):
            o = old_stats[nm]
            rec["before"] = {k: o.get(k) for k in ("luma_mean", "luma_std", "lr_seam_ratio", "tb_seam_ratio")}
        # 写临时/部署目标
        if args.no_deploy:
            dst_dirs = [PREVIEW / "try"]
        else:
            dst_dirs = [REPO_MAT, GAME_MAT]
        n_name = "walnut_fluted_normal" if nm == "walnut_fluted" else f"{nm}_n"
        for d in dst_dirs:
            d.mkdir(parents=True, exist_ok=True)
            if is_rgba:
                write_rgba_vtf(d / f"{nm}.vtf", arr)
            else:
                write_vtf(d / f"{nm}.vtf", img, normal=False)
                write_vtf(d / f"{n_name}.vtf", normal, normal=True)
            (d / f"{nm}.vmt").write_text(VMT_TPL[nm], encoding="utf-8", newline="\n")
        # 统计新图接缝与法线
        def seam(x):
            x = x.astype(np.float32)
            if x.ndim == 2:
                x = x[..., None]
            lr = float(np.abs(x[:, 0] - x[:, -1]).mean()) / (float(np.abs(np.diff(x, axis=1)).mean()) + 1e-6)
            tb = float(np.abs(x[0, :] - x[-1, :]).mean()) / (float(np.abs(np.diff(x, axis=0)).mean()) + 1e-6)
            return round(lr, 3), round(tb, 3)
        rec["lr_seam_ratio"], rec["tb_seam_ratio"] = seam(arr[..., :3])
        if normal is not None:
            narr = np.asarray(normal, np.float32)
            rec["normal"] = {
                "filename": n_name + ".vtf",
                "rgb_mean": [round(float(narr[..., i].mean()), 2) for i in range(3)],
                "tilt_xy_mean": round(float(np.abs(narr[..., :2] - 128.0).mean()), 2),
                "lr_seam_ratio": seam(narr)[0],
                "tb_seam_ratio": seam(narr)[1],
            }
        # 记录 SHA256，便于部署后一致性复核
        for fn in ([f"{nm}.vtf", f"{nm}.vmt"] if is_rgba else [f"{nm}.vtf", f"{n_name}.vtf", f"{nm}.vmt"]):
            p = REPO_MAT / fn if not args.no_deploy else PREVIEW / "try" / fn
            if p.exists():
                rec.setdefault("sha256", {})[fn] = hashlib.sha256(p.read_bytes()).hexdigest().upper()
        stats["materials"][nm] = rec
        # curtain_glass 生成的是 RGBA 浮点数组，其余为 PIL RGB；拼板统一转 RGB
        rgb_img = Image.fromarray(np.clip(arr[..., :3] + 0.5, 0, 255).astype(np.uint8), "RGB") if is_rgba else img
        pairs.append((nm, rgb_img, normal))
        print(f"[OK] {nm:16s} L={rec['luma_mean']:6.1f} std={rec['luma_std']:5.1f} "
              f"seam={rec['lr_seam_ratio']}/{rec['tb_seam_ratio']}"
              + (f" alpha={rec['alpha_mean']}±{rec['alpha_std']}" if is_rgba else "")
              + (f" Nxy={rec['normal']['tilt_xy_mean']} Nseam={rec['normal']['lr_seam_ratio']}/{rec['normal']['tb_seam_ratio']}" if normal else ""),
              flush=True)

    if len(pairs) == len(NAMES):
        make_after_sheet(pairs, PREVIEW / "after_albedo.jpg")
        n_pairs = [(f"{nm}_normal", n) for nm, _, n in pairs if n is not None]
        n_r = (len(n_pairs) + 2) // 3
        cell, pad, lh = 300, 8, 26
        sheet = Image.new("RGB", (3 * (cell + pad) + pad, n_r * (cell + lh + pad) + pad), (24, 24, 26))
        dr = ImageDraw.Draw(sheet)
        for i, (nm, im) in enumerate(n_pairs):
            x = pad + (i % 3) * (cell + pad)
            y = pad + (i // 3) * (cell + lh + pad)
            sheet.paste(im.resize((cell, cell), Image.LANCZOS), (x, y))
            dr.text((x + 2, y + cell + 4), nm, fill=(235, 235, 235))
        sheet.save(PREVIEW / "after_normal.jpg", quality=92)
        if not args.no_deploy:
            (REPORTS / "r619_city_facade_stats.json").write_text(
                json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[STATS] {REPORTS / 'r619_city_facade_stats.json'}")
    print(f"[DONE] {len(pairs)} materials; {'no-deploy' if args.no_deploy else 'deployed repo+game'}")


if __name__ == "__main__":
    main()
