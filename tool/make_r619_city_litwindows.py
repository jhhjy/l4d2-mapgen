# -*- coding: utf-8 -*-
# R619-M7 城市亮窗六变体材质 M-P2 生成器（全中文注释）
# ============================================================================
# 背景（R619-M6 报告遗留）：
#   1) 三图 VMF 实际引用 6 张亮窗变体（window_lit_warm_{hi,dim,sil} 与
#      window_lit_cool_{hi,dim,sil}），每图合计 144 面，是配楼夜景的主要发光面；
#   2) 旧版由 make_r603_litwindows.py 生成：1024×512 DXT1 硬边矢量画，
#      吊灯/百叶/显示器轮廓生硬、像剪贴画，与 R619-M6 的焦外实拍风 tower_win_lit_cool 不统一；
#   3) 本批按“先实拍逻辑、后合成”的思路重做 6 张 UnlitGeneric 自发光窗景：
#      - 室内天花线性灯、磨砂隔断、工位/显示器/座椅、半拉百叶与台灯光池全部做
#        景深柔焦 + 分级泛光，玻璃外仅留深色铝合金窗框/横档保持锐利（镜头在窗外）；
#      - 仍保持 2 开间×1 层 1024×512 构图、原材质名、UnlitGeneric 与 VMT 键值不变；
#      - 亮度均值回标旧版实测值（111.56 / 78.93 / 37.05 / 108.66 / 77.49 / 37.34），
#        避免换材质后整张夜景曝光漂移；
#      - 输出 BGR888 未压缩 VTF（含完整 mip 链），同时写 repo 与游戏 loose。
#
# 用法：
#   python make_r619_city_litwindows.py --out <暂存目录> --no-final-stats   # 试生成
#   python make_r619_city_litwindows.py                                     # 定版写 repo + 游戏 loose
# ============================================================================
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
REPO_MAT = REPO / "materials" / "coord2map"
GAME_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2") / "materials" / "coord2map"
WORK = Path(r"D:\L4D2_Work\_r619_city_mat\m7_preview")
BACKUP = Path(r"D:\L4D2_Work\_r619_city_mat\backup_m7_old")
REPORTS = REPO / "reports"
FIGURES = REPORTS / "figures"
sys.path.insert(0, str(REPO / "tool"))
from hq_r565_to_vtf import write_vtf  # 复用已验证的 BGR888 + mip 链 VTF 落盘

W, H = 1024, 512
BAY = W // 2
LUMA = np.array([0.299, 0.587, 0.114], np.float32)

# 旧版六张亮窗实测亮度均值（R619-M6 审计 m6_before_stats.json；用于回标不漂移）
TARGET_LUMA = {
    "window_lit_warm_hi": 111.56,
    "window_lit_warm_dim": 78.93,
    "window_lit_warm_sil": 37.05,
    "window_lit_cool_hi": 108.66,
    "window_lit_cool_dim": 77.49,
    "window_lit_cool_sil": 37.34,
}

# 暖/冷两套色板：室内暗部、墙面亮/暗、地面、顶棚、灯芯、泛光、显示器、百叶、窗框
PAL = {
    "warm": {
        "dark": (20, 14, 10), "wall_hi": (224, 162, 98), "wall_lo": (112, 64, 36),
        "floor": (44, 27, 17), "ceil": (240, 198, 138), "tube": (255, 242, 210),
        "bloom": (255, 182, 102), "halo": (176, 108, 52), "desk": (34, 21, 13),
        "screen": (166, 208, 238), "lamp": (255, 190, 104), "blind": (208, 158, 96),
        "blind_dark": (66, 44, 27), "frame": (22, 19, 17), "frame_hi": (98, 88, 73),
        "partition": (214, 166, 108), "partition_bar": (82, 52, 30),
    },
    "cool": {
        "dark": (12, 18, 27), "wall_hi": (144, 176, 200), "wall_lo": (52, 75, 99),
        "floor": (22, 31, 43), "ceil": (186, 213, 233), "tube": (240, 248, 255),
        "bloom": (136, 178, 212), "halo": (74, 118, 152), "desk": (16, 23, 32),
        "screen": (126, 206, 240), "lamp": (255, 206, 142), "blind": (126, 158, 182),
        "blind_dark": (30, 44, 58), "frame": (16, 20, 26), "frame_hi": (70, 88, 104),
        "partition": (126, 164, 192), "partition_bar": (30, 48, 66),
    },
}


def smoothstep(e0: float, e1: float, x) -> np.ndarray:
    """平滑阈值过渡，用于墙/地/顶交界与灯晕软边。"""
    t = np.clip((x - e0) / max(1e-6, (e1 - e0)), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def to_img(rgb: np.ndarray) -> Image.Image:
    """浮点 RGB 转 PIL（四舍五入并夹取 0~255）。"""
    return Image.fromarray(np.clip(rgb + 0.5, 0, 255).astype(np.uint8), "RGB")


def screen_blend(base: np.ndarray, layer: np.ndarray) -> np.ndarray:
    """滤色叠加：用于灯光/显示器泛光，不把亮部硬压成纯白。"""
    return 255.0 - (255.0 - np.clip(base, 0, 255)) * (255.0 - np.clip(layer, 0, 255)) / 255.0


def alpha_over(base: np.ndarray, layer_rgba: np.ndarray) -> np.ndarray:
    """RGBA 浮点层按 alpha 叠到 RGB 底图。"""
    a = layer_rgba[..., 3:4] / 255.0
    return base * (1.0 - a) + layer_rgba[..., :3] * a


def blur_mask(mask_img: Image.Image, radius: float) -> np.ndarray:
    """灰度遮罩高斯模糊后返回 0~1 浮点数组。"""
    return np.asarray(mask_img.filter(ImageFilter.GaussianBlur(radius)), np.float32) / 255.0


def paint_rgba(draw_fn, blur: float = 0.0) -> np.ndarray:
    """在透明 RGBA 画布上绘制后返回浮点 RGBA 数组（blur>0 时整体柔焦）。"""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(img, "RGBA"))
    if blur > 0:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(img, np.float32)


def resize_to_mean(rgb: np.ndarray, target_luma: float) -> np.ndarray:
    """按 Rec.601 亮度均值线性回标（逐通道同增益，不偏移色相）。"""
    lum = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    gain = target_luma / max(1e-6, float(lum.mean()))
    return rgb * gain


def seam_ratio(arr: np.ndarray) -> list[float]:
    """接缝差/内部相邻差均值比（窗框压边时边界为同色框，≈0 表示无接缝）。"""
    a = arr.astype(np.float32)
    if a.ndim == 2:
        a = a[..., None]
    lr = float(np.abs(a[:, 0] - a[:, -1]).mean()) / (float(np.abs(np.diff(a, axis=1)).mean()) + 1e-6)
    tb = float(np.abs(a[0, :] - a[-1, :]).mean()) / (float(np.abs(np.diff(a, axis=0)).mean()) + 1e-6)
    return [round(lr, 3), round(tb, 3)]


def stats_of(img: Image.Image, path: Path | None = None) -> dict:
    """统计 VTF 的尺寸、格式、字节、亮度分位、接缝与 SHA256。"""
    rgb = img.convert("RGB")
    arr = np.asarray(rgb, np.float32)
    lum = arr @ LUMA
    rec = {
        "width": rgb.width, "height": rgb.height, "format": "BGR888",
        "bytes": int(path.stat().st_size) if path else None,
        "mips": int(max(rgb.width, rgb.height).bit_length() - 1) + 1,
        "luma_mean": round(float(lum.mean()), 2),
        "luma_std": round(float(lum.std()), 2),
        "luma_p5_p95": [round(float(np.percentile(lum, 5)), 2), round(float(np.percentile(lum, 95)), 2)],
        "rgb_mean": [round(float(arr[..., i].mean()), 2) for i in range(3)],
        "seam": seam_ratio(arr),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest() if path else None,
    }
    return rec


# ---------------------------------------------------------------------------
# 1) 房间基础光场：天花/背墙/地面三段渐变 + 每开间纵向明暗
# ---------------------------------------------------------------------------
def room_base(kind: str, level: str) -> np.ndarray:
    """返回未加灯与家具的室内底图（float RGB）。"""
    p = PAL[kind]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = (yy + 0.5) / H
    ul = ((xx + 0.5) % BAY) / BAY
    bay_idx = (xx >= BAY).astype(np.float32)
    # 各档基础照明强度：hi 室内全亮、dim 部分灯关、sil 熄灯仅剩环境反射
    k = {"hi": 0.96, "dim": 0.64, "sil": 0.24}[level]
    # 两开间略有明暗差（右开间稍亮 5%，避免镜像重复感）
    bay_gain = 0.96 + 0.08 * bay_idx
    # 三段颜色：天花 0~0.25H、墙面 0.25~0.76H、地面 0.76~H（软交界）
    t_cw = smoothstep(0.245, 0.285, v)
    t_wf = smoothstep(0.735, 0.795, v)
    # 墙面自上而下渐暗、地面向底部压暗的权重曲线
    wall_grad = 1.0 - 0.72 * smoothstep(0.26, 0.78, v)
    floor_grad = 1.0 - 0.38 * smoothstep(0.76, 1.0, v)
    # 先把天花/墙/地分别广播到整幅再按过渡权重混合
    ceil_full = np.broadcast_to(
        np.array(p["ceil"], np.float32)[None, None, :] * (1.0 - 0.14 * v[..., None])
        + np.array(p["wall_hi"], np.float32)[None, None, :] * (0.14 * v[..., None]),
        (H, W, 3)).copy()
    wall_full = np.broadcast_to(
        np.array(p["wall_lo"], np.float32)[None, None, :]
        + (np.array(p["wall_hi"], np.float32) - np.array(p["wall_lo"], np.float32))[None, None, :]
        * wall_grad[..., None], (H, W, 3)).copy()
    floor_full = np.broadcast_to(
        np.array(p["floor"], np.float32)[None, None, :] * floor_grad[..., None], (H, W, 3)).copy()
    content = ceil_full * (1.0 - t_cw[..., None]) + wall_full * t_cw[..., None]
    content = content * (1.0 - t_wf[..., None]) + floor_full * t_wf[..., None]
    # 每开间横向体积感：中间略亮，两侧压暗；加一点烟囱式竖向暗带（柱位）打破平
    vol = 1.0 - 0.18 * ((ul - 0.50) / 0.50) ** 2
    vol -= 0.08 * np.exp(-((ul - 0.05) / 0.055) ** 2) + 0.08 * np.exp(-((ul - 0.95) / 0.055) ** 2)
    # 天花下方墙面光池（灯带洗墙的柔和亮区），让上半墙不再是一整片平色
    wash = np.exp(-((ul - 0.50) / 0.34) ** 2) * np.exp(-((v - 0.385) / 0.17) ** 2)
    content *= (vol * (1.0 + 0.16 * wash))[..., None] * (k * bay_gain)[..., None]
    # 天花/墙交界的一道柔和檐口暗影，建立“有天花板的室内”纵深
    cornice = np.exp(-((v - 0.262) / 0.012) ** 2)
    content *= (1.0 - 0.30 * cornice)[..., None]
    # 踢脚线暗带（墙/地交界）
    skirt = np.exp(-((v - 0.752) / 0.014) ** 2)
    content *= (1.0 - 0.24 * skirt)[..., None]
    # 熄灯档整体压向冷/暖夜色，保留很弱的墙地层次
    if level == "sil":
        dark = np.array(p["dark"], np.float32)
        content = content * 0.86 + dark[None, None, :] * 0.16
    return content.astype(np.float32)


# ---------------------------------------------------------------------------
# 2) 磨砂隔断/背墙书架（焦外建筑纵深，不做硬格栅线）
# ---------------------------------------------------------------------------
def add_back_architecture(content: np.ndarray, kind: str, level: str, rng: np.random.Generator) -> np.ndarray:
    """背墙：冷色为磨砂玻璃隔断+矮柜，暖色为木饰面+书架+矮柜+壁灯；统一柔焦建立纵深。"""
    p = PAL[kind]
    if kind == "cool":
        def draw(d: ImageDraw.ImageDraw):
            col = tuple(p["partition"]) + (78 if level != "sil" else 54,)
            bar = tuple(p["partition_bar"]) + (132 if level != "sil" else 92,)
            for b in range(2):
                x0, x1 = b * BAY + 30, (b + 1) * BAY - 30
                y0, y1 = 0.425 * H, 0.625 * H
                d.rectangle([x0, y0, x1, y1], fill=col)
                # 隔断顶沿灯槽反光、中横档与竖向铝框
                d.rectangle([x0, y0, x1, y0 + 5], fill=tuple(p["tube"]) + (118,))
                d.rectangle([x0, 0.532 * H - 2, x1, 0.532 * H + 2], fill=bar)
                for k in range(1, 5):
                    mx = x0 + (x1 - x0) * k / 5.0 + rng.uniform(-4, 4)
                    d.rectangle([mx - 3, y0, mx + 3, y1], fill=bar)
                # 磨砂隔断下方长条矮柜（深色压边，给远排工位一个落地依托）
                d.rectangle([x0 + 4, 0.598 * H, x1 - 4, 0.646 * H], fill=(20, 30, 42, 178))
                d.rectangle([x0 + 4, 0.598 * H, x1 - 4, 0.604 * H], fill=(84, 108, 130, 110))
        content = alpha_over(content, paint_rgba(draw, blur=3.6))
    else:
        def draw(d: ImageDraw.ImageDraw):
            # 暖色背墙：木饰面分格 + 左半书架 + 右侧挂画/矮柜 + 每开间错位壁灯
            for b in range(2):
                x0, x1 = b * BAY + 26, (b + 1) * BAY - 26
                y0, y1 = 0.385 * H, 0.635 * H
                d.rectangle([x0, y0, x1, y1], fill=(128, 76, 42, 84 if level != "sil" else 56))
                # 木饰面竖向分缝 + 顶部压条
                for k in range(1, 7):
                    mx = x0 + (x1 - x0) * k / 7.0
                    d.rectangle([mx - 2, y0, mx + 2, y1], fill=(42, 24, 13, 102))
                d.rectangle([x0, y0, x1, y0 + 4], fill=(214, 166, 108, 96))
                # 书架（左右开间镜像错位，避免两开间完全相同）
                if b == 0:
                    sx0, sx1 = x0 + 10, x0 + int((x1 - x0) * 0.42)
                else:
                    sx0, sx1 = x0 + int((x1 - x0) * 0.55), x1 - 10
                d.rectangle([sx0 - 4, y0 + 6, sx1 + 4, y1 - 30], fill=(38, 22, 12, 132))
                rows = 4
                for row in range(rows):
                    yy = y0 + 10 + row * int((y1 - y0 - 42) / rows)
                    d.rectangle([sx0, yy + 40, sx1, yy + 44], fill=(28, 16, 9, 172))
                    n_books = 10
                    for j in range(n_books):
                        bx = sx0 + 4 + j * (sx1 - sx0 - 6) / n_books + rng.uniform(-1.5, 1.5)
                        bh = rng.uniform(22, 36)
                        bc = [(156, 76, 46), (182, 126, 68), (88, 50, 34), (208, 158, 92),
                              (108, 82, 52), (140, 92, 58), (66, 42, 30)][int(rng.integers(0, 7))]
                        d.rectangle([bx, yy + 40 - bh, bx + 8, yy + 40], fill=bc + (158,))
                # 挂画/软包背景墙（另一侧）
                gx0 = sx1 + 28 if b == 0 else sx0 - 160
                d.rectangle([gx0, y0 + 22, gx0 + 112, y0 + 112], fill=(72, 42, 24, 118))
                d.rectangle([gx0 + 9, y0 + 31, gx0 + 103, y0 + 103], fill=(190, 140, 86, 66))
                # 矮柜/餐边柜
                d.rectangle([x0 + 10, 0.596 * H, x1 - 10, 0.640 * H], fill=(34, 20, 11, 160))
                d.rectangle([x0 + 10, 0.596 * H, x1 - 10, 0.602 * H], fill=(190, 132, 78, 110))
        content = alpha_over(content, paint_rgba(draw, blur=3.8))
        # 暖色背墙壁灯：成对暖光晕 + 小灯罩（焦外光斑，给木饰面暖色层次）
        if level != "sil":
            glow = Image.new("L", (W, H), 0)
            gd = ImageDraw.Draw(glow)
            for b in range(2):
                for sx in (b * BAY + 118, (b + 1) * BAY - 118):
                    sy = 0.425 * H
                    gd.ellipse([sx - 34, sy - 28, sx + 34, sy + 34], fill=150 if level == "hi" else 95)
                    gd.ellipse([sx - 8, sy - 12, sx + 8, sy + 8], fill=235)
            g_s = blur_mask(glow, 8.0)
            g_l = blur_mask(glow, 26.0)
            content = screen_blend(content, np.clip(
                g_s[..., None] * np.array(p["lamp"], np.float32) * 0.72
                + g_l[..., None] * np.array(p["bloom"], np.float32) * 0.42, 0, 255))
    return content


# ---------------------------------------------------------------------------
# 3) 天花线性灯 + 筒灯：核心锐利、两级泛光（与 M6 塔楼窗景同语法）
# ---------------------------------------------------------------------------
def add_ceiling_lights(content: np.ndarray, kind: str, level: str, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """返回 (加灯后的内容, 显示器/灯具预泛光层保留数组)。"""
    p = PAL[kind]
    core_mask = Image.new("L", (W, H), 0)
    cd = ImageDraw.Draw(core_mask)
    # 灯位：每开间顶部一条线性灯带（旧版位置 y≈46..64，保留视觉记忆但改圆角细线）
    for b in range(2):
        x0 = b * BAY + 62
        x1 = (b + 1) * BAY - 62
        ty0, ty1 = 45, 61
        if level == "hi":
            cd.rounded_rectangle([x0, ty0, x1, ty1], radius=5, fill=255)
        elif level == "dim":
            # 三盏隔一亮：0/2 亮，中间关；亮度略低
            seg = (x1 - x0) // 3
            for i in (0, 2):
                a = x0 + i * seg + 4
                e = x0 + (i + 1) * seg - 6
                cd.rounded_rectangle([a, ty0 + 2, e, ty1 - 2], radius=4, fill=225)
        else:
            # 熄灯：只留极暗灯具轮廓（不发光）
            cd.rounded_rectangle([x0, ty0 + 3, x1, ty1 - 3], radius=4, fill=0)
        # 主窗内天花两枚小筒灯（hi/dim 亮，sil 灭）
        if level in ("hi", "dim"):
            for sx in (b * BAY + 146, (b + 1) * BAY - 146):
                yy = 122
                rr = 5.0 if level == "hi" else 3.6
                cd.ellipse([sx - rr, yy - rr, sx + rr, yy + rr], fill=220)
    cm = np.asarray(core_mask, np.float32) / 255.0
    bloom_s = blur_mask(core_mask, 9.0)
    bloom_l = blur_mask(core_mask, 40.0)
    core = cm[..., None] * np.array(p["tube"], np.float32)
    b_s = bloom_s[..., None] * np.array(p["bloom"], np.float32) * (0.66 if level == "hi" else 0.5)
    b_l = bloom_l[..., None] * np.array(p["halo"], np.float32) * (0.55 if level == "hi" else 0.4)
    content = screen_blend(content, np.clip(b_s + b_l, 0, 255))
    content = screen_blend(content, core * 0.94)
    # 熄灯档的灯具外壳暗轮廓（避免顶部一条死白白带）
    if level == "sil":
        def draw_fixture(d: ImageDraw.ImageDraw):
            for b in range(2):
                x0, x1 = b * BAY + 62, (b + 1) * BAY - 62
                d.rounded_rectangle([x0, 46, x1, 60], radius=4, fill=(38, 34, 30, 120))
        content = alpha_over(content, paint_rgba(draw_fixture, blur=0.7))
    return content, np.zeros((H, W, 3), np.float32)


# ---------------------------------------------------------------------------
# 4) 工位/长桌/显示器/座椅/台灯：整层画完柔焦，显示器另加泛光
# ---------------------------------------------------------------------------
def draw_workstation_row(d: ImageDraw.ImageDraw, kind: str, level: str, bay: int,
                         y_desk: float, mon_w: float, mon_h: float, n_mon: int,
                         x_margin: float, desk_h: float, chair_w: float, chair_h: float,
                         seed_tag: int, near: bool, on_flags: list[bool]) -> None:
    """在单个开间画一排工位（桌面+桌腿+显示器+键盘+座椅背影），带固定随机错落。"""
    p = PAL[kind]
    r = np.random.default_rng(91700 + bay * 100 + seed_tag)
    x0 = bay * BAY + x_margin * BAY
    x1 = (bay + 1) * BAY - x_margin * BAY
    desk_col = tuple(p["desk"]) + (240,)
    edge_col = tuple(min(255, int(v * 1.85 + 22)) for v in p["desk"]) + (118,)
    # 桌面板 + 前沿受光 + 桌下暗空间
    d.rectangle([x0, y_desk, x1, y_desk + desk_h], fill=desk_col)
    d.rectangle([x0, y_desk, x1, y_desk + max(2.0, desk_h * 0.18)], fill=edge_col)
    d.rectangle([x0, y_desk + desk_h, x1, y_desk + desk_h + (30 if near else 18)],
                fill=(8, 10, 14, 135 if near else 110))
    # 桌腿：两端 + 中间一根，给长桌落地支撑
    leg_h = 32 if near else 18
    for lx in (x0 + 12, x0 + (x1 - x0) * 0.50, x1 - 12):
        d.rectangle([lx - 2.5, y_desk + desk_h, lx + 2.5, y_desk + desk_h + leg_h], fill=desk_col)
    span = x1 - x0
    for i in range(n_mon):
        cx = x0 + span * (i + 0.5) / n_mon + r.uniform(-0.016, 0.016) * BAY
        dy = r.uniform(-0.004, 0.004) * H
        y_top = y_desk - mon_h - max(2.0, mon_w * 0.06) + dy
        # 显示器外壳、屏幕、支架底座
        d.rounded_rectangle([cx - mon_w / 2, y_top, cx + mon_w / 2, y_top + mon_h],
                            radius=max(2.0, mon_w * 0.055), fill=(13, 16, 21, 246))
        on = on_flags[i] if i < len(on_flags) else False
        if on:
            inset = max(2.5, mon_w * 0.065)
            sc = np.array(p["screen"], np.float32)
            if level == "sil":
                sc *= 0.82
            elif level == "dim":
                sc = sc * 0.76 + np.array(p["lamp"], np.float32) * 0.14
            d.rounded_rectangle([cx - mon_w / 2 + inset, y_top + inset, cx + mon_w / 2 - inset,
                                 y_top + mon_h - inset], radius=max(1.5, mon_w * 0.03),
                                fill=tuple(int(v) for v in sc) + (210,))
            # 屏幕上沿亮带 + 下半部压低，模拟真实屏幕/桌面内容分区
            d.rectangle([cx - mon_w / 2 + inset, y_top + inset, cx + mon_w / 2 - inset,
                         y_top + inset + max(1.8, mon_h * 0.12)], fill=(240, 247, 252, 168))
            d.rectangle([cx - mon_w / 2 + inset, y_top + inset + mon_h * 0.56,
                         cx + mon_w / 2 - inset, y_top + mon_h - inset], fill=(16, 28, 42, 72))
        else:
            d.rounded_rectangle([cx - mon_w / 2 + 5, y_top + 5, cx + mon_w / 2 - 5, y_top + mon_h - 5],
                                radius=2, fill=(24, 30, 38, 214))
        d.rectangle([cx - mon_w * 0.055, y_top + mon_h, cx + mon_w * 0.055, y_desk], fill=desk_col)
        d.rectangle([cx - mon_w * 0.19, y_desk - max(2.5, mon_w * 0.035),
                     cx + mon_w * 0.19, y_desk], fill=desk_col)
        # 键盘 + 文件纸/马克杯小物（打破每工位完全一样）
        d.rectangle([cx - mon_w * 0.34, y_desk - max(2.0, mon_w * 0.022),
                     cx + mon_w * 0.34, y_desk], fill=(44, 60, 78, 150))
        if near:
            mx = cx + mon_w * 0.62
            d.rounded_rectangle([mx - 5, y_desk - 12, mx + 5, y_desk - 1], radius=2,
                                fill=(52, 38, 28, 195))
            d.arc([mx + 2, y_desk - 9, mx + 10, y_desk - 2], start=270, end=90,
                  fill=(52, 38, 28, 195), width=2)
            px = cx - mon_w * 0.68
            d.rectangle([px - 16, y_desk - 3, px + 16, y_desk], fill=(176, 168, 148, 115))
        # 座椅背影：错落偏左/偏右，略缩；靠背 + 扶手 + 座面，不做成胶囊
        cw = chair_w * (0.95 if i % 2 == 0 else 0.84)
        ch = chair_h * (1.0 if i % 2 == 0 else 0.90)
        cx2 = cx + mon_w * (0.13 if i % 2 == 0 else -0.11)
        y_ch = y_desk + desk_h * (0.56 if near else 0.32)
        d.rounded_rectangle([cx2 - cw / 2, y_ch, cx2 + cw / 2, y_ch + ch],
                            radius=cw * 0.20, fill=(14, 18, 24, 224))
        d.rounded_rectangle([cx2 - cw * 0.40, y_ch + ch * 0.52, cx2 + cw * 0.40, y_ch + ch],
                            radius=cw * 0.14, fill=(11, 14, 19, 230))
        d.line([(cx2 - cw / 2 + 2, y_ch + ch * 0.28), (cx2 - cw / 2 - 4, y_ch + ch * 0.72)],
               fill=(14, 18, 24, 210), width=4)
        d.line([(cx2 + cw / 2 - 2, y_ch + ch * 0.28), (cx2 + cw / 2 + 4, y_ch + ch * 0.72)],
               fill=(14, 18, 24, 210), width=4)
        d.arc([cx2 - cw / 2 + 2, y_ch + 2, cx2 + cw / 2 - 2, y_ch + ch * 0.75],
              start=168, end=232, fill=(72, 92, 112, 82), width=max(1, int(mon_w * 0.022)))


def draw_warm_lounge(d: ImageDraw.ImageDraw, kind: str, bay: int) -> None:
    """暖色右开间远区：会客沙发 + 茶几 + 落地灯，替代第二张办公桌，形成酒店/商业大堂感。"""
    bx0 = bay * BAY
    # 沙发：靠背、座垫、两只扶手、底部暗影
    sx0, sy0 = bx0 + 0.34 * BAY, 0.640 * H
    back_col = (58, 35, 21, 212)
    seat_col = (70, 43, 26, 218)
    d.rounded_rectangle([sx0, sy0, sx0 + 190, sy0 + 48], radius=13, fill=back_col)
    d.rounded_rectangle([sx0 - 8, sy0 + 34, sx0 + 198, sy0 + 70], radius=11, fill=seat_col)
    d.rounded_rectangle([sx0 - 14, sy0 + 22, sx0 + 16, sy0 + 74], radius=9, fill=back_col)
    d.rounded_rectangle([sx0 + 174, sy0 + 22, sx0 + 204, sy0 + 74], radius=9, fill=back_col)
    d.rectangle([sx0 + 12, sy0 + 66, sx0 + 20, sy0 + 78], fill=(26, 15, 9, 220))
    d.rectangle([sx0 + 170, sy0 + 66, sx0 + 178, sy0 + 78], fill=(26, 15, 9, 220))
    # 茶几椭圆面 + 桌脚
    d.ellipse([sx0 + 56, sy0 + 84, sx0 + 160, sy0 + 100], fill=(38, 23, 14, 205))
    d.rectangle([sx0 + 80, sy0 + 97, sx0 + 86, sy0 + 112], fill=(30, 18, 11, 190))
    d.rectangle([sx0 + 132, sy0 + 97, sx0 + 138, sy0 + 112], fill=(30, 18, 11, 190))
    # 落地灯灯杆 + 灯罩（柔焦后是暖色剪影，灯晕另计）
    lx = sx0 + 222
    d.line([(lx, sy0 + 40), (lx, sy0 + 112)], fill=(32, 20, 12, 204), width=3)
    d.polygon([(lx - 17, sy0 + 36), (lx + 17, sy0 + 36), (lx + 11, sy0 + 12), (lx - 11, sy0 + 12)],
              fill=(42, 26, 15, 225))


def add_furniture(content: np.ndarray, kind: str, level: str, rng: np.random.Generator) -> tuple[np.ndarray, Image.Image]:
    """画远/近两排工位、暖色会客沙发、桌面小物；返回内容与显示器发光蒙版（用于泛光）。"""
    p = PAL[kind]
    screens_mask = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(screens_mask)
    hi, dim, sil = level == "hi", level == "dim", level == "sil"
    # 各开间屏幕开关表（固定，避免随机变化导致视觉噪点）：dim 部分熄屏，sil 仅留一盏近排笔记本/显示器
    far_flags = {
        0: {"hi": [True, True, True], "dim": [True, False, True], "sil": [False, False, False]}[level],
        1: {"hi": [True, True], "dim": [True, False], "sil": [False, False]}[level],
    }
    near_flags = {
        0: {"hi": [True, True], "dim": [True, False], "sil": [False, True]}[level],
        1: {"hi": [True, True], "dim": [True, False], "sil": [True, False]}[level],
    }
    far_n = {0: 3, 1: 2}
    # 暖色右开间把远排改成会客区，近排只保留一张靠右长桌，避免与左开间镜像
    warm_sofa_bay = (kind == "warm" and 1)

    def draw_all(d: ImageDraw.ImageDraw):
        for bay in range(2):
            bx0 = bay * BAY
            # 远排（桌面 v≈0.605H）：小显示器 + 座椅，dim/sil 时部分被百叶遮挡
            if not (warm_sofa_bay and bay == 1):
                draw_workstation_row(d, kind, level, bay, 0.605 * H, 36.0, 25.0, far_n[bay],
                                     0.085 if bay == 0 else 0.105, 8.0, 40.0, 42.0, 11,
                                     near=False, on_flags=far_flags[bay])
            if warm_sofa_bay and bay == 1:
                draw_warm_lounge(d, kind, bay)
            # 近排（桌面 v≈0.755H）：2 台大显示器（bay1 略窄，给不同开间一点节奏差）
            nm = 2 if bay == 0 else 2
            draw_workstation_row(d, kind, level, bay, 0.755 * H, 74.0 if bay == 0 else 68.0,
                                 48.0, nm, 0.058 if bay == 0 else 0.075, 14.0,
                                 78.0, 80.0, 23, near=True, on_flags=near_flags[bay])
            # 桌面局部受光细线（近排前沿）
            d.rectangle([bx0 + 34, 0.755 * H + 14, bx0 + BAY - 34, 0.755 * H + 16],
                        fill=tuple(min(255, int(v * 1.7 + 16)) for v in p["desk"]) + (104,))
            # 暖色左开间：近排桌角一盆绿植（商务酒店/餐厅常见），压成焦外剪影
            if kind == "warm" and bay == 0:
                px, py = bx0 + 0.085 * BAY, 0.733 * H
                d.rectangle([px - 11, py, px + 11, py + 18], fill=(48, 31, 21, 210))
                for ang, ll in ((-58, 30), (-32, 38), (-10, 42), (14, 36), (40, 28)):
                    ex = px + np.sin(np.radians(ang)) * ll
                    ey = py - np.cos(np.radians(ang)) * ll
                    d.line([(px, py), (ex, ey)], fill=(22, 46, 28, 190), width=3)
                    d.ellipse([ex - 8, ey - 11, ex + 8, ey + 11], fill=(26, 56, 34, 190))

    layer = paint_rgba(draw_all, blur=1.45 if level != "sil" else 1.20)
    content = alpha_over(content, layer)

    # 显示器发光蒙版：按相同坐标重画屏幕亮块并加柔光（柔焦后仍可读，但不会像剪贴画）
    def draw_screens(d: ImageDraw.ImageDraw):
        for bay in range(2):
            # 远排
            if not (warm_sofa_bay and bay == 1):
                x0 = bay * BAY + (0.085 if bay == 0 else 0.105) * BAY
                x1 = (bay + 1) * BAY - (0.085 if bay == 0 else 0.105) * BAY
                n = far_n[bay]
                for i in range(n):
                    if not far_flags[bay][i]:
                        continue
                    cx = x0 + (x1 - x0) * (i + 0.5) / n
                    y_top = 0.605 * H - 25.0 - 2.0
                    d.rounded_rectangle([cx - 13, y_top + 2, cx + 13, y_top + 21], radius=2, fill=200)
            # 近排
            x0 = bay * BAY + (0.058 if bay == 0 else 0.075) * BAY
            x1 = (bay + 1) * BAY - (0.058 if bay == 0 else 0.075) * BAY
            mw = 74.0 if bay == 0 else 68.0
            for i in range(2):
                if not near_flags[bay][i]:
                    continue
                cx = x0 + (x1 - x0) * (i + 0.5) / 2.0
                y_top = 0.755 * H - 48.0 - 4.0
                half = mw / 2 - 8
                d.rounded_rectangle([cx - half, y_top + 5, cx + half, y_top + 43], radius=3, fill=220)
    draw_screens(sd)
    sm = np.asarray(screens_mask.filter(ImageFilter.GaussianBlur(1.3)), np.float32) / 255.0
    sb = blur_mask(screens_mask, 11.0)
    content = screen_blend(content, sm[..., None] * np.array(p["screen"], np.float32) * 0.76)
    content = screen_blend(content, sb[..., None] * np.array(p["screen"], np.float32) * 0.25)
    return content, screens_mask


# ---------------------------------------------------------------------------
# 4.5) 抛光地面倒影：顶灯与亮屏在近处地面拉出柔焦竖条（压在家具之前，家具剪影遮挡）
# ---------------------------------------------------------------------------
def add_floor_reflection(content: np.ndarray, kind: str, level: str) -> np.ndarray:
    """在 v=0.80..0.955H 地面加顶灯/屏幕竖向倒影；强度 hi>dim>sil，绝不压过主体。"""
    p = PAL[kind]
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    strength = {"hi": 1.0, "dim": 0.72, "sil": 0.46}[level]
    for bay in range(2):
        bx = bay * BAY
        # 顶灯反射：位于每开间中部偏右的宽竖条
        md.rounded_rectangle([bx + 0.40 * BAY, 0.798 * H, bx + 0.60 * BAY, 0.948 * H],
                             radius=18, fill=int(105 * strength))
        # 近排亮屏反射：对应两台显示器中心
        for i, frac in enumerate((0.29, 0.71)):
            if level == "sil" and not ((bay == 0 and i == 1) or (bay == 1 and i == 0)):
                continue
            if level == "dim" and i == 1:
                continue
            cx = bx + frac * BAY
            md.rounded_rectangle([cx - 26, 0.800 * H, cx + 26, 0.930 * H],
                                 radius=12, fill=int(88 * strength))
    m = blur_mask(mask, 15.0)
    # 地面渐隐遮罩：越靠底部越弱
    yy = np.arange(H, dtype=np.float32)[:, None]
    fade = smoothstep(0.790 * H, 0.825 * H, yy) * (1.0 - smoothstep(0.930 * H, 0.972 * H, yy))
    tint = (np.array(p["bloom"], np.float32) * 0.55 + np.array(p["screen"], np.float32) * 0.45)
    content = screen_blend(content, np.clip((m * fade)[..., None] * tint[None, None, :] * 0.62, 0, 255))
    return content


# ---------------------------------------------------------------------------
# 5) 半拉百叶：dim 遮上半部、sil 遮大半部；柔焦 + 底部投影 + 细叶片反光
# ---------------------------------------------------------------------------
def add_blinds(content: np.ndarray, kind: str, level: str, rng: np.random.Generator) -> tuple[np.ndarray, list[float]]:
    """返回加百叶后的内容与该图每开间百叶下沿 y；hi 档不加。"""
    if level == "hi":
        return content, []
    p = PAL[kind]
    drops = []
    for bay in range(2):
        if level == "dim":
            drop = rng.uniform(0.355, 0.445) * H
        else:
            drop = rng.uniform(0.545, 0.635) * H
        drops.append(float(drop))
    def draw(d: ImageDraw.ImageDraw):
        for bay, drop in enumerate(drops):
            x0, x1 = bay * BAY + 15, (bay + 1) * BAY - 15
            y0 = 95.0  # 横档下沿以下才开始垂百叶
            alpha = 104 if level == "dim" else 158
            base_col = tuple(p["blind"]) + (alpha,)
            d.rectangle([x0, y0, x1, drop], fill=base_col)
            # 横向叶片：亮片 + 暗缝交替（线距 8px，柔焦后像半透百叶）
            yy = y0 + 3.0
            while yy < drop - 3:
                d.rectangle([x0, yy, x1, yy + 2.4], fill=tuple(p["blind_dark"]) + (98,))
                d.rectangle([x0, yy + 2.4, x1, yy + 4.6], fill=tuple(min(255, int(v * 1.08)) for v in p["blind"]) + (62,))
                yy += 8.2
            # 百叶下沿铝轨 + 下方落影（柔边）
            d.rectangle([x0, drop - 4, x1, drop + 1], fill=tuple(p["blind_dark"]) + (146,))
            d.rectangle([x0, drop + 1, x1, drop + 10], fill=(8, 10, 14, 42))
    layer = paint_rgba(draw, blur=0.95)
    content = alpha_over(content, layer)
    return content, drops


# ---------------------------------------------------------------------------
# 6) 熄灯档台灯光池：暖色台灯逆光 + 灯罩剪影，高光溢出百叶下沿
# ---------------------------------------------------------------------------
def add_desk_lamps(content: np.ndarray, kind: str, level: str, drops: list[float]) -> np.ndarray:
    """dim/sil 档加斜臂台灯暖光池：不规则椭圆光斑 + 桌面/地面光斑 + 真实斜臂灯罩剪影，避免圆形图标感。"""
    if level == "hi":
        return content
    p = PAL[kind]
    glow_mask = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(glow_mask)
    shade_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shd = ImageDraw.Draw(shade_layer, "RGBA")
    desk_y = 0.755 * H
    for bay in range(2):
        # 台灯位置：不同开间错开且都偏离中心，避免两开间镜像
        lx = bay * BAY + (0.30 if bay == 0 else 0.68) * BAY
        base_x = lx + 24
        strength = 1.0 if level == "sil" else 0.56
        # 椭圆光池：墙面竖向溢光 + 桌面横向光斑 + 地面反射条（不是正圆）
        gd.ellipse([lx - 52, 0.585 * H, lx + 52, 0.755 * H], fill=int(42 * strength))
        gd.ellipse([lx - 105, 0.705 * H, lx + 105, 0.820 * H], fill=int(108 * strength))
        gd.ellipse([lx - 40, 0.715 * H, lx + 42, 0.790 * H], fill=int(168 * strength))
        gd.ellipse([lx - 10, 0.690 * H, lx + 12, 0.732 * H], fill=int(245 * strength))
        # 地面/桌面反光竖条
        gd.ellipse([lx - 34, 0.800 * H, lx + 20, 0.955 * H], fill=int(56 * strength))
        # 斜臂台灯剪影：底座→立杆→斜臂→灯罩（灯罩朝左下方发光）
        shade_col = tuple(p["desk"]) + (242,)
        shd.ellipse([base_x - 17, desk_y - 7, base_x + 17, desk_y + 2], fill=shade_col)
        shd.line([(base_x, desk_y - 3), (base_x - 2, 0.690 * H)], fill=shade_col, width=5)
        shd.line([(base_x - 2, 0.690 * H), (lx - 6, 0.658 * H)], fill=shade_col, width=4)
        # 灯罩（梯形，开口朝左下）
        shd.polygon([(lx - 8, 0.646 * H), (lx + 12, 0.654 * H), (lx + 2, 0.686 * H),
                     (lx - 30, 0.678 * H)], fill=shade_col)
        # 灯罩内沿一点暖色反光（面积很小，不产生矢量边）
        shd.polygon([(lx - 26, 0.675 * H), (lx, 0.682 * H), (lx - 2, 0.676 * H),
                     (lx - 22, 0.669 * H)], fill=tuple(p["lamp"]) + (130,))
    gm_c = np.asarray(glow_mask.filter(ImageFilter.GaussianBlur(6.5)), np.float32) / 255.0
    gm_s = np.asarray(glow_mask.filter(ImageFilter.GaussianBlur(17)), np.float32) / 255.0
    gm_l = np.asarray(glow_mask.filter(ImageFilter.GaussianBlur(48)), np.float32) / 255.0
    glow = gm_c[..., None] * np.array(p["lamp"], np.float32) * 0.36
    glow += gm_s[..., None] * np.array(p["lamp"], np.float32) * 0.68
    glow += gm_l[..., None] * np.array(p["bloom"], np.float32) * 0.42
    content = screen_blend(content, np.clip(glow, 0, 255))
    shade = np.asarray(shade_layer.filter(ImageFilter.GaussianBlur(1.35)), np.float32)
    content = alpha_over(content, shade)
    return content


# ---------------------------------------------------------------------------
# 7) 玻璃微反光 + 窗框内侧落影 + 清晰铝框/横档
# ---------------------------------------------------------------------------
def add_frame_and_sheen(content: np.ndarray, kind: str) -> np.ndarray:
    """在柔焦室内之上叠玻璃极弱竖向反光、框内落影与锐利深色铝合金窗框。"""
    p = PAL[kind]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ul = ((xx + 0.5) % BAY) / BAY
    # 极弱竖向天光反射（无斜向带、无大块云斑；避免重复纹理时出现花斑）
    sheen = 0.055 * np.exp(-((ul - 0.22) / 0.19) ** 2) * (0.82 + 0.18 * np.cos((yy / H - 0.4) * 3.0))
    content = screen_blend(content, sheen[..., None] * np.array([118, 144, 168], np.float32))

    # 焦点在窗框：框内外缘先在室内一侧压一道窄落影（不扩展到整间）
    top, bottom, side, mull, ty0, ty1 = 22.0, 26.0, 14.0, 14.0, 84.0, 94.0
    d_edge = np.minimum.reduce([
        xx - side, W - side - 1 - xx, yy - top, H - bottom - 1 - yy,
        np.abs(xx - BAY),  # 中竖梃中心近似
    ])
    # 横档附近单独算竖向落影
    t_edge = np.minimum(np.abs(yy - ty0), np.abs(yy - ty1))
    d_all = np.minimum(d_edge, t_edge)
    shade = np.where(d_all >= 0, np.exp(-d_all / 8.5), 0.0)
    content *= (1.0 - 0.42 * shade)[..., None]

    # 窗框层（锐利）：外框 + 中竖梃 + 横档
    def draw_frame(d: ImageDraw.ImageDraw):
        col = tuple(p["frame"]) + (255,)
        hi = tuple(p["frame_hi"]) + (205,)
        sh = (8, 11, 16, 255)
        # 外框四条 + 中梃 + 横档（全部实心填充）
        d.rectangle([0, 0, W, int(top)], fill=col)
        d.rectangle([0, int(H - bottom), W, H], fill=col)
        d.rectangle([0, 0, int(side), H], fill=col)
        d.rectangle([int(W - side), 0, W, H], fill=col)
        d.rectangle([BAY - int(mull / 2), 0, BAY + int(mull / 2), H], fill=col)
        d.rectangle([0, int(ty0), W, int(ty1)], fill=col)
        # 受光倒角细线：上/左亮，右/下暗（镜头从左上来光）
        d.rectangle([int(side), int(top), W - int(side), int(top) + 1], fill=hi)
        d.rectangle([int(side), int(top), int(side) + 1, H - int(bottom)], fill=hi)
        d.rectangle([BAY - int(mull / 2), int(top), BAY - int(mull / 2) + 1, H - int(bottom)], fill=hi)
        d.rectangle([0, int(ty0), W, int(ty0) + 1], fill=hi)
        d.rectangle([int(W - side) - 1, 0, int(W - side), H], fill=sh)
        d.rectangle([0, int(H - bottom) - 1, W, int(H - bottom)], fill=sh)
        d.rectangle([BAY + int(mull / 2) - 1, 0, BAY + int(mull / 2), H], fill=sh)
        d.rectangle([0, int(ty1) - 1, W, int(ty1)], fill=sh)
        # 下窗台顶面一点环境反光，避免死黑
        d.rectangle([int(side) + 2, int(H - bottom) - 3, W - int(side) - 2, int(H - bottom) - 2],
                    fill=(54, 58, 62, 130))
    frame = paint_rgba(draw_frame, blur=0.0)
    content = alpha_over(content, frame)
    return content


# ---------------------------------------------------------------------------
# 8) 六张亮窗变体主入口
# ---------------------------------------------------------------------------
def make_litwindow(kind: str, level: str, seed: int) -> Image.Image:
    """生成单张 1024×512 亮窗变体：基础光场→背墙→顶灯→工位→百叶→台灯→玻璃/窗框→回标。"""
    rng = np.random.default_rng(seed)
    content = room_base(kind, level)
    content = add_back_architecture(content, kind, level, rng)
    content, _ = add_ceiling_lights(content, kind, level, rng)
    content = add_floor_reflection(content, kind, level)
    content, _ = add_furniture(content, kind, level, rng)
    content, drops = add_blinds(content, kind, level, rng)
    content = add_desk_lamps(content, kind, level, drops)
    # 室内整体极轻镜头柔焦（0.45px；窗外看室内天然略失焦），窗框之后单独锐利叠加
    content = np.asarray(to_img(content).filter(ImageFilter.GaussianBlur(0.45)), np.float32)
    content = add_frame_and_sheen(content, kind)
    # 回标旧版亮度均值：灯芯可能 clip，迭代 3 次让最终 uint8 均值贴近旧值
    name = f"window_lit_{kind}_{level}"
    for _ in range(3):
        content = np.clip(content, 0, 255)
        content = resize_to_mean(content, TARGET_LUMA[name])
    content = np.clip(content, 0, 255)
    # 极细颗粒防渐变色带（不改观感）
    content += rng.normal(0.0, 0.72, content.shape).astype(np.float32)
    return to_img(content)


# ---------------------------------------------------------------------------
# VMT 中文说明（保留全部旧键与缩进，不新增 envmap）
# ---------------------------------------------------------------------------
VMT_COMMENTS = {
    "window_lit_warm_hi": "// 【R619-M7】暖色整亮档：1024×512 焦外酒店/商业内景——天花线性灯+暖木饰面/书架+两排工位/会客沙发+清晰深色铝窗框（均值 111.56 对齐旧版）",
    "window_lit_warm_dim": "// 【R619-M7】暖色半亮档：半拉百叶+隔盏亮灯+台灯补光+焦外工位/书架（均值 78.93 对齐旧版）",
    "window_lit_warm_sil": "// 【R619-M7】暖色熄灯档：大半百叶垂下+桌面暖色台灯光池/亮屏笔记本+深色铝框（均值 37.05 对齐旧版）",
    "window_lit_cool_hi": "// 【R619-M7】冷色整亮档：1024×512 焦外写字楼夜景——双列线性灯+磨砂玻璃隔断+两排工位/显示器/座椅+清晰深色铝窗框（均值 108.66 对齐旧版）",
    "window_lit_cool_dim": "// 【R619-M7】冷色半亮档：半拉百叶+隔盏亮灯+部分亮屏+焦外磨砂隔断/工位（均值 77.49 对齐旧版）",
    "window_lit_cool_sil": "// 【R619-M7】冷色熄灯档：大半百叶垂下+暖色台灯光池/亮屏笔记本电脑+深色铝框（均值 37.34 对齐旧版）",
}


def build_vmt(name: str, old_text: str) -> str:
    """在旧 VMT 大括号后插入一行中文注释，保留旧键值与缩进。"""
    lines = old_text.replace("\r\n", "\n").split("\n")
    lines = [ln for ln in lines if not ln.lstrip().startswith("//")]
    out, inserted = [], False
    for ln in lines:
        out.append(ln)
        if not inserted and ln.strip() == "{":
            out.append("\t" + VMT_COMMENTS[name])
            inserted = True
    return "\n".join(out).rstrip() + "\n"


# ---------------------------------------------------------------------------
# 拼板与统计输出
# ---------------------------------------------------------------------------
JOBS = [
    ("window_lit_warm_hi", "warm", "hi", 619701),
    ("window_lit_warm_dim", "warm", "dim", 619702),
    ("window_lit_warm_sil", "warm", "sil", 619703),
    ("window_lit_cool_hi", "cool", "hi", 619711),
    ("window_lit_cool_dim", "cool", "dim", 619712),
    ("window_lit_cool_sil", "cool", "sil", 619713),
]
ORDER = [j[0] for j in JOBS]


def make_sheet(items: list[tuple[str, Image.Image]], out_path: Path, cols: int = 3,
               cell_w: int = 420, cell_h: int | None = None, labels: list[str] | None = None) -> None:
    """生成带名称标签的拼板；items 为 (key, PIL)，宽幅图按比例缩放不拉伸。"""
    if not items:
        return
    cell_h = cell_h or int(cell_w * H / W)
    pad, lh = 8, 24
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (cell_w + pad) + pad, rows * (cell_h + lh + pad) + pad), (22, 22, 24))
    dr = ImageDraw.Draw(sheet)
    for i, (nm, im) in enumerate(items):
        x = pad + (i % cols) * (cell_w + pad)
        y = pad + (i // cols) * (cell_h + lh + pad)
        im2 = im.convert("RGB")
        scale = min(cell_w / im2.width, cell_h / im2.height)
        nw, nh = max(1, int(im2.width * scale)), max(1, int(im2.height * scale))
        th = im2.resize((nw, nh), Image.LANCZOS)
        bg = Image.new("RGB", (cell_w, cell_h), (20, 20, 22))
        bg.paste(th, ((cell_w - nw) // 2, (cell_h - nh) // 2))
        sheet.paste(bg, (x, y))
        dr.text((x + 3, y + cell_h + 4), labels[i] if labels else nm, fill=(238, 238, 238))
    sheet.save(out_path, quality=93)


def make_old_decode(path: Path) -> Image.Image:
    """解码旧版 VTF（DXT1 或 BGR888），失败返回灰底占位。"""
    try:
        sys.path.insert(0, str(Path(r"D:\L4D2_Work\_r619_city_mat")))
        from audit_m6_inputs import decode as _decode
        img, _, _ = _decode(path)
        return img.convert("RGB")
    except Exception as exc:
        print("WARN decode old", path, exc)
        return Image.new("RGB", (W, H), (30, 30, 32))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="只生成某个/某些变体（逗号分隔）")
    ap.add_argument("--out", default="", help="输出目录（默认写 repo materials/coord2map）")
    ap.add_argument("--no-deploy", action="store_true", help="不镜像到游戏 loose")
    ap.add_argument("--no-final-stats", action="store_true", help="试生成：不写 reports 定版统计与对比图")
    args = ap.parse_args()
    only = [s.strip() for s in args.only.split(",") if s.strip()]
    names = [n for n in ORDER if not only or n in only]
    out_dir = Path(args.out) if args.out else REPO_MAT
    out_dir.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    staging = out_dir != REPO_MAT

    # 读取旧版统计（若存在）用于对照
    before = {}
    old_stats_path = Path(r"D:\L4D2_Work\_r619_city_mat\m6_preview\m6_before_stats.json")
    if old_stats_path.exists():
        try:
            before = json.loads(old_stats_path.read_text(encoding="utf-8")).get("materials", {})
        except Exception:
            before = {}

    results = {}
    after_imgs: dict[str, Image.Image] = {}
    for name, kind, level, seed in JOBS:
        if name not in names:
            continue
        print(f"[GEN] {name} ({kind}/{level}) ...", flush=True)
        img = make_litwindow(kind, level, seed)
        vtf_path = out_dir / f"{name}.vtf"
        write_vtf(vtf_path, img, normal=False)
        rec = {"after": stats_of(img, vtf_path)}
        # VMT 基于备份旧版（保证重复运行不累加注释）
        old_vmt = BACKUP / f"{name}.vmt"
        if not old_vmt.exists():
            old_vmt = REPO_MAT / f"{name}.vmt"
        new_vmt = build_vmt(name, old_vmt.read_text(encoding="utf-8"))
        (out_dir / f"{name}.vmt").write_text(new_vmt, encoding="utf-8")
        rec["vmt_after_sha256"] = hashlib.sha256(new_vmt.encode("utf-8")).hexdigest()
        old_vtf = BACKUP / f"{name}.vtf"
        if old_vtf.exists():
            old_img = make_old_decode(old_vtf)
            old_arr = np.asarray(old_img, np.float32)
            old_lum = old_arr @ LUMA
            rec["before"] = {
                "width": old_img.width, "height": old_img.height, "format": "DXT1",
                "bytes": int(old_vtf.stat().st_size),
                "luma_mean": round(float(old_lum.mean()), 2),
                "luma_std": round(float(old_lum.std()), 2),
                "luma_p5_p95": [round(float(np.percentile(old_lum, 5)), 2),
                                round(float(np.percentile(old_lum, 95)), 2)],
                "seam": seam_ratio(old_arr),
            }
        results[name] = rec
        after_imgs[name] = img
        print(f"  after {img.size} luma={rec['after']['luma_mean']} std={rec['after']['luma_std']} "
              f"p5/p95={rec['after']['luma_p5_p95']} seam={rec['after']['seam']} bytes={rec['after']['bytes']}", flush=True)

    # 预览与对比图（全量运行才生成完整拼板，控制jpg图片数量）
    if all(n in after_imgs for n in ORDER):
        make_sheet([(n, after_imgs[n]) for n in ORDER], WORK / "after_albedo_sheet.jpg", cols=3, cell_w=420)
        # 2×2 平铺检查（每张缩成 257×128 再平铺，观察相邻窗格是否重复/突兀）
        tile_items = []
        for n in ORDER:
            small = after_imgs[n].resize((256, 128), Image.LANCZOS)
            tile = Image.new("RGB", (512, 256))
            for ty in range(2):
                for tx in range(2):
                    tile.paste(small, (tx * 256, ty * 128))
            tile_items.append((n, tile))
        make_sheet(tile_items, WORK / "tile_check_2x2.jpg", cols=3, cell_w=420)
        # 1:1 裁切细节（中部内景 + 窗框交界）
        crop_items = []
        for n in ORDER:
            crop_items.append((n + "_crop", after_imgs[n].crop((0, 0, 512, 512))))
        make_sheet(crop_items, WORK / "crop_check_1to1.jpg", cols=3, cell_w=360)
        # 旧/新逐行对比
        rows_imgs = []
        for n in ORDER:
            old_img = make_old_decode(BACKUP / f"{n}.vtf")
            rows_imgs.append((n + "_old", old_img))
            rows_imgs.append((n + "_new", after_imgs[n]))
        make_sheet(rows_imgs, WORK / "compare_all.jpg", cols=2, cell_w=450)
        # repo 交付图（旧/新）
        FIGURES.mkdir(parents=True, exist_ok=True)
        make_sheet([(n, after_imgs[n]) for n in ORDER], FIGURES / "r619_city_litwindows_after.png",
                   cols=3, cell_w=320)
        make_sheet([(n, make_old_decode(BACKUP / f"{n}.vtf")) for n in ORDER],
                   FIGURES / "r619_city_litwindows_before.png", cols=3, cell_w=320)

    # 定版统计
    if not staging and not args.no_final_stats:
        final_path = REPORTS / "r619_city_litwindows_stats.json"
        all_res = {}
        if final_path.exists():
            try:
                all_res = json.loads(final_path.read_text(encoding="utf-8")).get("materials", {})
            except Exception:
                all_res = {}
        all_res.update(results)
        payload = {
            "round": "R619-M7",
            "generated_by": "tool/make_r619_city_litwindows.py",
            "materials": {n: all_res[n] for n in ORDER if n in all_res},
            "notes": "UnlitGeneric 自发光亮窗六变体；1024×512 BGR888 未压缩；亮度均值按 Rec.601 回标旧版；"
                     "接缝比=边界差/内部相邻差均值（窗框压边时≈0）。",
        }
        final_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[STATS] {final_path}")
    else:
        (WORK / "staging_stats.json").write_text(json.dumps({"materials": results}, ensure_ascii=False, indent=2),
                                                 encoding="utf-8")

    # 部署到游戏 loose
    deployed = 0
    if not staging and not args.no_deploy:
        GAME_MAT.mkdir(parents=True, exist_ok=True)
        for name in names:
            for ext in ("vmt", "vtf"):
                shutil.copy2(out_dir / f"{name}.{ext}", GAME_MAT / f"{name}.{ext}")
                deployed += 1
        print(f"[DEPLOY] {deployed} files -> {GAME_MAT}")
    elif staging:
        print(f"[STAGING] {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())