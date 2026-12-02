# -*- coding: utf-8 -*-
"""R110：生成 metro_c2 共享天花板材质 metro_ceiling（albedo + normal）。
程序化生成、不下载外部素材；保持 512×512 DXT1/DXT5、VTF 7.4，兼容 L4D2。
"""
from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from srctools.vtf import VTF, ImageFormats, VTFFlags

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
ASSETS = ROOT / "maps" / "r110_ceiling_assets" / "materials" / "coord2map"
PREVIEW = ROOT / "reports"
SIZE = 512
PANEL = 128
SEAM = 3
rng = np.random.default_rng(20261128)


def low_noise(scale: float, amp: float) -> np.ndarray:
    """生成低频噪声（按高斯模糊后归一化）。"""
    raw = rng.normal(0, 1, (SIZE, SIZE)).astype(np.float32)
    im = Image.fromarray(((raw - raw.min()) / max(1, raw.max() - raw.min()) * 255).astype(np.uint8))
    arr = np.array(im.filter(ImageFilter.GaussianBlur(scale)), dtype=np.float32)
    arr = (arr - arr.mean()) / max(1e-6, arr.std())
    return arr * amp


def make_albedo() -> Image.Image:
    """生成 4×4 金属吊顶板：接缝、色差、渗水痕、灰尘与锈点。"""
    base = np.array([82.0, 83.0, 80.0], dtype=np.float32)
    arr = np.ones((SIZE, SIZE, 3), dtype=np.float32) * base
    # 大范围旧化以亮度为主，只给极轻的冷暖偏移，避免出现彩色噪声。
    lum = low_noise(26, 4.2) + rng.normal(0, 1.4, (SIZE, SIZE))
    tint = np.array([1.1, 0.2, -0.9], dtype=np.float32)
    arr += lum[:, :, None] + tint[None, None, :]
    # 每块板轻微色差和上下渐变，打破完全同色。
    panel_bias = [-4.0, 1.5, 4.5, -1.5, 2.5, -3.0, 3.0, -1.0,
                  4.0, -2.5, 1.0, -4.5, -0.5, 3.5, -2.0, 2.0]
    k = 0
    for py in range(4):
        for px in range(4):
            y0, y1 = py * PANEL, (py + 1) * PANEL
            x0, x1 = px * PANEL, (px + 1) * PANEL
            arr[y0:y1, x0:x1, :] += panel_bias[k]
            grad = np.linspace(2.2, -2.0, PANEL, dtype=np.float32)[:, None]
            arr[y0:y1, x0:x1, :] += grad[:, :, None]
            k += 1
    # 板缝：深灰主缝 + 一侧轻微高光，模拟金属板折边。
    for p in range(1, 4):
        c = p * PANEL
        arr[:, c - SEAM:c + 1, :] = np.array([38.0, 39.0, 38.0])
        arr[:, c + 1, :] += 5.0
        arr[c - SEAM:c + 1, :, :] = np.array([38.0, 39.0, 38.0])
        arr[c + 1, :, :] += 5.0
    # 大块渗水/烟熏斑，跨过板缝，避免单块图案循环。
    stain_layer = Image.new("L", (SIZE, SIZE), 0)
    draw = Image.new("RGB", (SIZE, SIZE), (0, 0, 0))
    from PIL import ImageDraw
    sd = ImageDraw.Draw(stain_layer)
    rd = ImageDraw.Draw(draw)
    for _ in range(13):
        cx, cy = rng.integers(0, SIZE, 2)
        rx, ry = rng.integers(22, 95), rng.integers(16, 78)
        v = int(rng.integers(10, 26))
        sd.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=v)
        rd.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(26, 24, 19))
    stain_layer = stain_layer.filter(ImageFilter.GaussianBlur(18))
    stain_rgb = np.array(draw, dtype=np.float32)
    alpha = np.array(stain_layer, dtype=np.float32)[:, :, None] / 255.0
    arr = arr * (1 - alpha * 0.55) + stain_rgb * (alpha * 0.55)
    # 细长水渍从部分板缝往下流。
    drip = Image.new("L", (SIZE, SIZE), 0)
    dd = ImageDraw.Draw(drip)
    for _ in range(9):
        x = int(rng.integers(8, SIZE - 8))
        y = int(rng.choice([128, 256, 384]))
        length = int(rng.integers(28, 105))
        dd.line((x, y, x + int(rng.integers(-2, 3)), y + length), fill=int(rng.integers(8, 20)), width=1)
    drip = drip.filter(ImageFilter.GaussianBlur(3))
    dalpha = np.array(drip, dtype=np.float32)[:, :, None] / 255.0
    arr = arr * (1 - dalpha * 0.35) + np.array([33, 31, 27], dtype=np.float32) * (dalpha * 0.35)
    # 细灰尘砂点与少量锈斑。
    speck = rng.random((SIZE, SIZE)) < 0.006
    arr[speck] -= rng.uniform(4, 12, speck.sum())[:, None]
    rust = rng.random((SIZE, SIZE)) < 0.0014
    arr[rust] = np.array([88.0, 57.0, 34.0]) + rng.normal(0, 5, (rust.sum(), 3))
    im = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(0.25))
    return im


def make_normal(albedo: Image.Image) -> Image.Image:
    """由接缝与微观高度生成浅法线，强度克制，避免塑料高光。"""
    gray = np.array(albedo.convert("L"), dtype=np.float32) / 255.0
    # 接缝处高度更低；整体再叠一层微噪声。
    height = gray + rng.normal(0, 0.008, gray.shape)
    gy, gx = np.gradient(height)
    strength = 2.4
    nx, ny, nz = -gx * strength, -gy * strength, np.ones_like(gx)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / length, ny / length, nz / length
    rgb = np.stack([(nx * 0.5 + 0.5) * 255, (ny * 0.5 + 0.5) * 255, (nz * 0.5 + 0.5) * 255], axis=2)
    return Image.fromarray(rgb.clip(0, 255).astype(np.uint8), "RGB")


def save_vtf(im: Image.Image, path: Path, normal: bool = False) -> None:
    """写 VTF 7.4；albedo 用 DXT1，法线用带 NORMAL 标志的 DXT5。"""
    if normal:
        tex = VTF(SIZE, SIZE, version=(7, 4), flags=VTFFlags.NORMAL | VTFFlags.HINT_DXT5,
                  fmt=ImageFormats.DXT5, bump_scale=1.0)
    else:
        tex = VTF(SIZE, SIZE, version=(7, 4), fmt=ImageFormats.DXT1)
    frame = tex.get()
    frame.copy_from(im.convert("RGBA").tobytes(), ImageFormats.RGBA8888)
    tex.compute_mipmaps()
    with path.open("wb") as f:
        tex.save(f, version=(7, 4))


def mean_rgb(im: Image.Image) -> list[float]:
    """RGB 均值。"""
    px = list(im.convert("RGB").getdata())
    return [round(sum(p[i] for p in px) / len(px), 1) for i in range(3)]


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    albedo = make_albedo()
    normal = make_normal(albedo)
    save_vtf(albedo, ASSETS / "metro_ceiling.vtf")
    save_vtf(normal, ASSETS / "metro_ceiling_n.vtf", normal=True)
    shutil.copy2(GAME / "materials" / "coord2map" / "metro_ceiling.vmt", ASSETS / "metro_ceiling.vmt")
    albedo.save(PREVIEW / "r110_ceiling_new.png")
    normal.save(PREVIEW / "r110_ceiling_new_n.png")
    print(f"ALBEDO={ASSETS / 'metro_ceiling.vtf'} {(ASSETS / 'metro_ceiling.vtf').stat().st_size}")
    print(f"NORMAL={ASSETS / 'metro_ceiling_n.vtf'} {(ASSETS / 'metro_ceiling_n.vtf').stat().st_size}")
    print(f"MEAN_NEW={mean_rgb(albedo)}")
    print(f"PREVIEW={PREVIEW / 'r110_ceiling_new.png'}")


if __name__ == "__main__":
    main()
