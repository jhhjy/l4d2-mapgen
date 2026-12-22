# -*- coding: utf-8 -*-
# R567-b10 临街橱窗玻璃材质生成（coord2map/shop_glass）
# 背景：b8/b9 实拍 synth_far 里官方 glass/urban_glass_03 的 164u 高通长橱窗在日光 + envmap 下整片过曝烧白；
#       b10 首版换成 coord2map/window_glass 后又因 albedo 过暗且无自发光，阴影里成整块死黑洞（dark 30%）。
# 方案：专用 shop_glass —— 深灰蓝玻璃底 + 斜向天光反射带 + 底部室内暖光/货架剪影 + 低强度自发光底噪，
#       阴影里的橱窗仍能读成"玻璃"而不是黑洞，日光下也不会烧白。
# 产出：materials/coord2map/shop_glass.vtf（1024, DXT1）+ shop_glass.vmt（法线复用 window_glass_n）；
#       预览与明度统计写到 D:\L4D2_Work\_r567_shopglass\。
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from srctools.vtf import VTF, VTFFlags, ImageFormats

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
REPO = HERE.parent
REPO_MAT = REPO / "materials" / "coord2map"
GAME_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2") / "materials" / "coord2map"
WORK = Path(r"D:\L4D2_Work\_r567_shopglass")
SIZE = 1024


def write_vtf(path: Path, img: Image.Image, fmt: ImageFormats) -> None:
    """srctools 落盘 VTF 7.4（DXT1，带 mip 链）。"""
    w, h = img.size
    vtf = VTF(w, h, version=(7, 4), fmt=fmt)
    frame = vtf.get()
    frame.copy_from(img.convert("RGBA").tobytes(), ImageFormats.RGBA8888)
    vtf.compute_mipmaps()
    with path.open("wb") as f:
        vtf.save(f)


def build_albedo() -> Image.Image:
    """程序化绘制 1024² 深灰蓝橱窗玻璃：竖向明暗渐变 + 斜向天光带 + 底部暖光橱内景 + 细窗棂。"""
    local = np.random.default_rng(20261219)
    y = np.linspace(0.0, 1.0, SIZE, dtype=np.float32)[:, None]      # 行：0 顶 → 1 底
    x = np.linspace(0.0, 1.0, SIZE, dtype=np.float32)[None, :]      # 列
    # 1) 竖向渐变底：顶部映天偏亮蓝灰，中部转深，底部最暗
    top = np.array([92, 106, 122], np.float32)
    mid = np.array([58, 68, 82], np.float32)
    bot = np.array([40, 47, 58], np.float32)
    t1 = np.clip(y / 0.45, 0, 1)[..., None]
    t2 = np.clip((y - 0.45) / 0.55, 0, 1)[..., None]
    base = (top * (1 - t1) + mid * t1) * (1 - t2) + bot * t2
    arr = np.broadcast_to(base, (SIZE, SIZE, 3)).astype(np.float32).copy()
    # 2) 每列低幅竖向条纹（像玻璃幕墙反射的楼影/云影）：平滑随机列噪声 ±5
    col = local.normal(0, 1, SIZE).astype(np.float32)
    col = np.convolve(col, np.ones(24, np.float32) / 24, mode="same")
    col = col / (np.abs(col).max() + 1e-6) * 6.5
    arr += col[None, :, None]
    # 3) 斜向天光反射带：三条左上→右下的柔光斜带（乘加，带一点灰蓝）
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    band = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band, "RGBA")
    for off, wid, a in ((260, 150, 26), (470, 70, 18), (760, 190, 20)):
        # 斜带：沿 (u*1.0 + v*0.62) 常量方向的多边形，宽度 wid
        pts = []
        for sx, sy in ((0, 0), (SIZE, 0), (SIZE, SIZE), (0, SIZE)):
            pts.append((sx, sy))
        poly = [(off - SIZE * 0.62, 0), (off + wid - SIZE * 0.62, 0),
                (off + wid, SIZE), (off, SIZE)]
        bd.polygon(poly, fill=(176, 192, 212, a))
    band = band.filter(ImageFilter.GaussianBlur(26))
    img = Image.alpha_composite(img, band)
    # 4) 底部橱内暖光（像室内灯透过玻璃）：底部 26% 渐显，两开间中心更亮
    warm = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    wd = ImageDraw.Draw(warm, "RGBA")
    for cx in (0.25, 0.75):
        x0 = (cx - 0.17) * SIZE; x1 = (cx + 0.17) * SIZE
        wd.rectangle([x0, 0.72 * SIZE, x1, SIZE], fill=(188, 150, 96, 54))
        wd.rectangle([(cx - 0.10) * SIZE, 0.78 * SIZE, (cx + 0.10) * SIZE, 0.90 * SIZE], fill=(226, 188, 122, 40))
    warm = warm.filter(ImageFilter.GaussianBlur(42))
    img = Image.alpha_composite(img, warm)
    # 5) 橱内货架/商品剪影 + 窗棂（低对比深色）
    d = ImageDraw.Draw(img, "RGBA")
    # 细窗棂：两根竖棂 + 上部一根横棂（每 512u 重复一次 → 256u 世界宽度一个开间）
    for mx in (0.0, 0.5):
        d.rectangle([mx * SIZE - 3, 0, mx * SIZE + 3, SIZE], fill=(26, 30, 36, 150))
    d.rectangle([0, 0.10 * SIZE, SIZE, 0.10 * SIZE + 7], fill=(26, 30, 36, 140))
    # 货架横板（两开间内各三层）
    for cx in (0.25, 0.75):
        for sh in (0.82, 0.88, 0.94):
            d.rectangle([(cx - 0.155) * SIZE, sh * SIZE, (cx + 0.155) * SIZE, sh * SIZE + 5],
                        fill=(18, 20, 24, 120))
        # 货架上的瓶罐小剪影（固定种子，形状随机）
        for _ in range(16):
            bx = cx + local.uniform(-0.135, 0.135)
            bw = local.uniform(0.012, 0.026)
            bh = local.uniform(0.028, 0.062)
            by = local.choice([0.82, 0.88, 0.94]) - bh
            d.rectangle([(bx - bw / 2) * SIZE, by * SIZE, (bx + bw / 2) * SIZE,
                         (by + bh) * SIZE], fill=(30, 30, 34, 95))
    # 6) 【R603-Q5】去掉原来的高频随机噪点：旧版 1px 级噪点配合 window_glass_n 法线 + phong 高光，
    #    在白天直射光下被放大成整片白麻点（c1 主街后向 s1 实拍整面白斑墙），读成花岗岩而不是玻璃。
    #    这里改为极平滑的低频竖向明暗（柔和大尺度反光），让深灰蓝玻璃面保持干净、有天空/楼影层次。
    arr2 = np.asarray(img.convert("RGB"), np.float32)
    smooth = local.normal(0, 1, (1, SIZE)).astype(np.float32)
    smooth = np.convolve(smooth[0], np.ones(96, np.float32) / 96, mode="same")
    smooth = smooth / (np.abs(smooth).max() + 1e-6) * 5.0
    arr2 += smooth[None, :, None] * np.linspace(1.0, 0.55, SIZE, dtype=np.float32)[:, None, None]
    return Image.fromarray(np.clip(arr2, 0, 255).astype(np.uint8), "RGB")


VMT = '''"LightmappedGeneric"
{
	"$basetexture" "coord2map/shop_glass"
	"$color" "[0.45 0.50 0.60]"
	"$surfaceprop" "glass"
	"$phong" "1"
	"$phongexponent" "42"
	"$phongboost" "0.16"
	"$phongtint" "[0.48 0.56 0.68]"
	"$phongfresnelranges" "[0.06 0.22 0.55]"
	"$selfillum" "1"
	"$selfillumtint" "[0.22 0.25 0.30]"
	"%keywords" "l4d2,city,facade"
}
'''


def main() -> int:
    WORK.mkdir(parents=True, exist_ok=True)
    img = build_albedo()
    out_vtf = REPO_MAT / "shop_glass.vtf"
    out_vmt = REPO_MAT / "shop_glass.vmt"
    write_vtf(out_vtf, img, ImageFormats.DXT1)
    out_vmt.write_text(VMT, encoding="utf-8")
    img.save(WORK / "preview.png")
    # 亮度统计（给报告引用）
    g = img.convert("L")
    arr = np.asarray(g, np.float32)
    stats = {"size": list(img.size), "mean": round(float(arr.mean()), 2),
             "p05": round(float(np.percentile(arr, 5)), 1),
             "p50": round(float(np.percentile(arr, 50)), 1),
             "p95": round(float(np.percentile(arr, 95)), 1),
             "vtf_bytes": out_vtf.stat().st_size}
    (WORK / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    # 同步到游戏目录（与仓库逐字节一致）
    GAME_MAT.mkdir(parents=True, exist_ok=True)
    for p in (out_vtf, out_vmt):
        shutil.copy2(p, GAME_MAT / p.name)
    print("SHOP_GLASS_OK", stats)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())