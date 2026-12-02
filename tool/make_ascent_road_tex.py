# 生成爬山地图专用的“压实砾石土路”贴图，避免原版 dirtfloor 在长坡上重复得太明显。
# 输出：512x512 无缝平铺 VTF + 法线 VTF + 配套 VMT + PNG 预览。
# v36：放弃 FFT 频谱噪声，改成周期性值噪声，彻底避免低频同心环/斜向网格；
# 同时补中频土斑、深色小砾石和一张低强度法线贴图，让近景不再是一块平滑的棕色板。
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from srctools.vtf import VTF

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "maps" / "_ascent_assets" / "materials" / "maze_ascent"
PREVIEW = ROOT / "reports" / "tex_probe" / "ascent_trail_preview.png"
PREVIEW_NORMAL = ROOT / "reports" / "tex_probe" / "ascent_trail_normal_preview.png"
N = 512
SEED = 20261125

OUT_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW.parent.mkdir(parents=True, exist_ok=True)


def periodic_value_noise(cells: int, seed: int) -> np.ndarray:
    """周期性值噪声：首尾严格无缝，插值用 smoothstep，避免网格折线。

    cells 是横向/纵向的控制点格数；值噪声只会在格点之间平滑过渡，
    不会像 FFT 频谱法那样在低频端形成同心圆状的随机场。
    """
    rng = np.random.default_rng(seed)
    grid = rng.normal(0.0, 1.0, (cells + 1, cells + 1))
    # 最后一行/列复制第一行/列，保证 0 和 cells 两个边界取值相同。
    grid[-1, :] = grid[0, :]
    grid[:, -1] = grid[:, 0]
    grid[-1, -1] = grid[0, 0]

    # 像素中心坐标映射到 0..cells，首尾不会踩到重复的格点。
    x = (np.arange(N, dtype=np.float32) + 0.5) / N * cells
    y = (np.arange(N, dtype=np.float32) + 0.5) / N * cells
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    tx = x - x0
    ty = y - y0
    # smoothstep，避免线性插值出现菱形/网格状折线。
    tx = tx * tx * (3.0 - 2.0 * tx)
    ty = ty * ty * (3.0 - 2.0 * ty)
    x1 = (x0 + 1) % cells
    y1 = (y0 + 1) % cells

    g00 = grid[y0[:, None], x0[None, :]]
    g10 = grid[y0[:, None], x1[None, :]]
    g01 = grid[y1[:, None], x0[None, :]]
    g11 = grid[y1[:, None], x1[None, :]]
    top = g00 + (g10 - g00) * tx[None, :]
    bot = g01 + (g11 - g01) * tx[None, :]
    field = top + (bot - top) * ty[:, None]
    field -= field.mean()
    field /= max(field.std(), 1e-6)
    return field


def octave_noise(cells: list[int], seed: int) -> np.ndarray:
    """把几层不同格距的值噪声叠成一层自然斑块，权重按频率衰减。"""
    out = np.zeros((N, N), dtype=np.float32)
    weight_sum = 0.0
    for i, c in enumerate(cells):
        weight = 1.0 / (1.7 ** i)
        out += weight * periodic_value_noise(c, seed + i * 17)
        weight_sum += weight
    out /= max(weight_sum, 1e-6)
    out -= out.mean()
    out /= max(out.std(), 1e-6)
    return out


def wrapped_ellipse(draw: ImageDraw.ImageDraw, cx: float, cy: float,
                    rx: float, ry: float, fill) -> None:
    """在 512 边界处复制绘制，保证平铺后看不到接缝断口。"""
    for dx in (-N, 0, N):
        for dy in (-N, 0, N):
            x = cx + dx
            y = cy + dy
            if x + rx < 0 or x - rx > N or y + ry < 0 or y - ry > N:
                continue
            draw.ellipse((x - rx, y - ry, x + rx, y + ry), fill=fill)


def build_texture() -> tuple[Image.Image, Image.Image]:
    rng = np.random.default_rng(SEED)

    # 大斑块负责土色深浅，中频负责踩踏/车辙留下的脏痕，细频只做砂粒。
    low = octave_noise([4, 8, 16], SEED + 1)
    mid = octave_noise([32, 64], SEED + 2)
    fine = octave_noise([128, 256], SEED + 3)

    # 基准灰褐土色；比 v34 略亮一点，夜间不至于糊成一块黑棕。
    base = np.array([102.0, 94.0, 79.0], dtype=np.float32)
    shade = low * 0.080 + mid * 0.040 + fine * 0.022
    rgb = base[None, None, :] * (1.0 + shade[..., None])

    # 低频冷暖偏移：让大片土面有干/湿、向阳/背阴的区别，而不是均匀刷色。
    rgb[..., 0] += low * 2.4
    rgb[..., 1] += low * 0.4
    rgb[..., 2] -= low * 1.8

    rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    base_img = Image.fromarray(rgb, "RGB").convert("RGBA")
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    # 细碎砾石：数量 900，半径 0.5..2.1 像素，整体偏暗，不做白边。
    # 旧版 2400 颗白边小石在引擎里会被 mipmap 拉成“白石子粥”，这里彻底避开。
    for _ in range(900):
        cx = float(rng.uniform(0, N))
        cy = float(rng.uniform(0, N))
        r = float(rng.uniform(0.5, 2.1))
        ry = r * float(rng.uniform(0.55, 0.95))
        base_l = int(rng.uniform(58, 104))
        alpha = int(rng.uniform(70, 150))
        wrapped_ellipse(draw, cx, cy, r, ry,
                        (base_l + 6, base_l, base_l - 6, alpha))

    # 少量稍大的裸石，颜色压在中灰褐，避免从土面里跳出来。
    for _ in range(28):
        cx = float(rng.uniform(0, N))
        cy = float(rng.uniform(0, N))
        rx = float(rng.uniform(2.0, 4.2))
        ry = rx * float(rng.uniform(0.5, 0.8))
        base_l = int(rng.uniform(76, 116))
        wrapped_ellipse(draw, cx, cy, rx, ry,
                        (base_l + 4, base_l, base_l - 7, int(rng.uniform(85, 135))))

    # 把半透明石子按 alpha 叠回土色底，避免引擎把 alpha 当成白色高光。
    img = Image.alpha_composite(base_img, img)

    # 平铺接缝：先 wrap 扩边再轻微模糊，裁回后边界不会出现暗线。
    arr = np.asarray(img, dtype=np.uint8)
    pad = 24
    padded = np.pad(arr, ((pad, pad), (pad, pad), (0, 0)), mode="wrap")
    blurred = Image.fromarray(padded, "RGBA").filter(ImageFilter.GaussianBlur(0.45))
    color = blurred.crop((pad, pad, pad + N, pad + N))

    # ---- 生成法线贴图 ----
    # 高度场：低频土坡 + 中频土包 + 细砂岩粒；再把砾石画成微微凸起的小包。
    height = low * 2.8 + mid * 1.3 + fine * 0.8
    height = (height - height.min()) / max(height.max() - height.min(), 1e-6)
    height_img = Image.fromarray((height * 255.0).astype(np.uint8), "L")
    hdraw = ImageDraw.Draw(height_img)
    # 用同一组随机种子重画砾石，保证法线和颜色里的石子位置一致。
    rng_h = np.random.default_rng(SEED)
    for _ in range(900):
        cx = float(rng_h.uniform(0, N))
        cy = float(rng_h.uniform(0, N))
        r = float(rng_h.uniform(0.5, 2.1))
        ry = r * float(rng_h.uniform(0.55, 0.95))
        wrapped_ellipse(hdraw, cx, cy, r, ry, int(rng_h.uniform(145, 190)))

    hp = np.asarray(height_img, dtype=np.float32) / 255.0
    pad_h = 2
    hp = np.pad(hp, ((pad_h, pad_h), (pad_h, pad_h)), mode="wrap")
    gy, gx = np.gradient(hp)
    gx = gx[pad_h:-pad_h, pad_h:-pad_h]
    gy = gy[pad_h:-pad_h, pad_h:-pad_h]
    # 法线强度压到 1.4，夜间只让石子有微弱立体感，不把路面做成搓衣板。
    strength = 1.4
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(nx)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= nlen
    ny /= nlen
    nz /= nlen
    normal = np.stack([
        (nx * 0.5 + 0.5) * 255.0,
        (ny * 0.5 + 0.5) * 255.0,
        (nz * 0.5 + 0.5) * 255.0,
        np.full_like(nx, 255.0),
    ], axis=-1)
    normal_img = Image.fromarray(np.clip(normal, 0, 255).astype(np.uint8), "RGBA")
    normal_img.save(PREVIEW_NORMAL)
    return color, normal_img


def save_vtf(img: Image.Image, path: Path) -> None:
    vtf = VTF(img.width, img.height, version=(7, 2))
    vtf._frames[(0, 0, 0)].copy_from(img.tobytes())
    try:
        vtf.compute_mipmaps()
    except Exception:
        pass
    with open(path, "wb") as f:
        vtf.save(f, version=(7, 2))


def main() -> None:
    img, normal = build_texture()
    img.save(PREVIEW)
    save_vtf(img, OUT_DIR / "ascent_trail.vtf")
    # v36 实机验证：L4D2 的 VertexLitGeneric 加载这张法线后会把米黄土路染成黄绿，
    # 且全亮模式下也偏色；因此只保留法线预览，不再打包 $bumpmap。
    vmt = (
        "VertexLitGeneric\n"
        "{\n"
        '\t$basetexture "maze_ascent/ascent_trail"\n'
        '\t$surfaceprop "dirt"\n'
        '\t$color "1.00 1.00 1.00"\n'
        "}\n"
    )
    (OUT_DIR / "ascent_trail.vmt").write_text(vmt, encoding="utf-8")
    print(f"written {OUT_DIR / 'ascent_trail.vtf'} {(OUT_DIR / 'ascent_trail.vtf').stat().st_size} bytes")
    print(f"preview {PREVIEW} {PREVIEW.stat().st_size} bytes")
    print(f"normal preview {PREVIEW_NORMAL} {PREVIEW_NORMAL.stat().st_size} bytes")


if __name__ == "__main__":
    main()
