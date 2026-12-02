# -*- coding: utf-8 -*-
"""R111：生成 wheat_c1 湿麦田共享材质 wheat_stubble（albedo + normal）。
程序化生成，不下载外部素材；512×512、DXT1/DXT5、VTF 7.4。
"""
from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from srctools.vtf import VTF, ImageFormats, VTFFlags

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
ASSETS = ROOT / "maps" / "r111_wheat_stubble_assets" / "materials" / "coord2map"
PREVIEW = ROOT / "reports"
SIZE = 512
rng = np.random.default_rng(20261128)


def periodic_noise(max_freq: int, count: int, amp: float) -> np.ndarray:
    """生成可平铺的低频噪声，避免 10m 周期贴图出现明显接缝。"""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    result = np.zeros((SIZE, SIZE), dtype=np.float32)
    for _ in range(count):
        fx = int(rng.integers(1, max_freq + 1))
        fy = int(rng.integers(1, max_freq + 1))
        phase = float(rng.uniform(0, 2 * np.pi))
        weight = float(rng.uniform(0.35, 1.0))
        result += weight * np.sin(2 * np.pi * (fx * xx + fy * yy) + phase)
    result -= result.mean()
    result /= max(1e-6, result.std())
    return result * amp


def puddle_mask() -> tuple[np.ndarray, list[tuple[int, int]]]:
    """生成不规则浅水洼掩码；水洼控制在 8–30px，约 0.3–1.2m。"""
    mask = Image.new("L", (SIZE, SIZE), 0)
    draw = ImageDraw.Draw(mask)
    centers = []
    # 固定种子，保证本轮产物可复现；水洼数量克制，避免 10m 周期重复。
    for _ in range(6):
        cx = int(rng.integers(42, SIZE - 42))
        cy = int(rng.integers(42, SIZE - 42))
        rx = int(rng.integers(10, 25))
        ry = int(rng.integers(6, 16))
        centers.append((cx, cy))
        pts = []
        verts = int(rng.integers(16, 22))
        for i in range(verts):
            ang = 2 * np.pi * i / verts
            wobble = float(rng.uniform(0.82, 1.08))
            # 沿 Y 轴略拉长，模拟车轮/农具压出的浅洼。
            pts.append((cx + rx * wobble * np.cos(ang),
                        cy + ry * 1.35 * wobble * np.sin(ang)))
        draw.polygon(pts, fill=255)
    # 软边，避免多边形水洼像灰色石块。
    mask = np.array(mask.filter(ImageFilter.GaussianBlur(1.3)), dtype=np.float32) / 255.0
    mask = np.clip(mask * 1.35, 0, 1)
    return mask, centers


def make_straw_layer(puddle: np.ndarray) -> np.ndarray:
    """画细短麦茬，避开水面；用 RGBA 覆盖层便于抗锯齿。"""
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(1500):
        x = float(rng.uniform(0, SIZE))
        y = float(rng.uniform(0, SIZE))
        length = float(rng.uniform(3, 12))
        angle = float(rng.normal(0, 0.14))
        dx = np.sin(angle) * length
        dy = -np.cos(angle) * length
        # 少量秸秆偏黄、少量发灰；宽度 1px，避免塑料感。
        tone = rng.uniform(0.0, 1.0)
        if tone < 0.12:
            col = (92, 86, 62, 150)
        elif tone < 0.65:
            col = (124, 101, 58, 205)
        else:
            col = (158, 130, 76, 230)
        for ox in (-SIZE, 0, SIZE):
            for oy in (-SIZE, 0, SIZE):
                d.line((x + ox, y + oy, x + dx + ox, y + dy + oy), fill=col, width=1)
    arr = np.array(layer, dtype=np.float32)
    # 水洼内不保留麦茬，避免“水下长草”。
    alpha = arr[:, :, 3] / 255.0
    alpha *= (1.0 - np.clip(puddle * 2.0, 0, 1))
    return np.dstack([arr[:, :, :3], alpha * 255])


def make_albedo() -> tuple[Image.Image, np.ndarray, list[tuple[int, int]]]:
    """湿土 + 麦茬 + 浅水洼；整体压暗，但保留可读的秸秆高光。"""
    base = np.array([49.0, 41.0, 30.0], dtype=np.float32)
    arr = np.ones((SIZE, SIZE, 3), dtype=np.float32) * base
    # 湿土大块色差与细颗粒；低频用可平铺噪声。
    lum = periodic_noise(5, 14, 4.5) + periodic_noise(16, 18, 2.0) + rng.normal(0, 1.2, (SIZE, SIZE))
    arr += lum[:, :, None]
    arr[:, :, 0] += 1.8  # 极轻暖褐偏移
    arr[:, :, 2] -= 1.0
    # 低洼潮斑：暗色、边缘模糊，不使用整片均匀湿膜。
    damp = np.clip(periodic_noise(7, 10, 1.0), 0, None)
    arr -= damp[:, :, None] * np.array([4.0, 3.2, 2.4], dtype=np.float32)

    puddle, centers = puddle_mask()
    straw = make_straw_layer(puddle)
    straw_rgb = straw[:, :, :3]
    straw_a = straw[:, :, 3:4] / 255.0
    arr = arr * (1.0 - straw_a) + straw_rgb * straw_a

    # 水洼边缘先压一圈湿泥，再铺暗褐色浅水；透明度 0.64 保留泥底。
    edge = np.array(
        Image.fromarray((puddle * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5),
                                                               ).filter(ImageFilter.GaussianBlur(4)),
        dtype=np.float32
    ) / 255.0
    ring = np.clip(edge - puddle, 0, 1)
    arr *= (1.0 - ring[:, :, None] * 0.45)

    water = np.array([37.0, 36.0, 32.0], dtype=np.float32)
    # 水面加极轻的上下渐变与细反光，不做镜面假水。
    grad = np.linspace(-2.0, 2.5, SIZE, dtype=np.float32)[:, None]
    water_arr = np.ones((SIZE, SIZE, 3), dtype=np.float32) * water
    water_arr += grad[:, :, None]
    shimmer = periodic_noise(20, 8, 1.0)
    water_arr += shimmer[:, :, None] * 0.5
    # 只在部分水面加冷灰反光，避免整块水洼发白像水泥。
    glint = puddle * np.clip(periodic_noise(14, 8, 1.0) - 0.7, 0, None)
    water_arr += glint[:, :, None] * np.array([12.0, 16.0, 18.0], dtype=np.float32)
    wp = (puddle * 0.64)[:, :, None]
    arr = arr * (1.0 - wp) + water_arr * wp

    # 水洼边缘的细泥点和少量小石子；不放大块白斑。
    speck = rng.random((SIZE, SIZE)) < 0.004
    arr[speck] -= rng.uniform(4, 12, speck.sum())[:, None]
    pebble = rng.random((SIZE, SIZE)) < 0.0014
    arr[pebble] = np.array([66.0, 58.0, 47.0]) + rng.normal(0, 5, (pebble.sum(), 3))

    im = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(0.25))
    return im, puddle, centers


def make_normal(albedo: Image.Image, puddle: np.ndarray) -> Image.Image:
    """水洼压平、湿土和麦茬保留微起伏；DXT5 法线。"""
    gray = np.array(albedo.convert("L"), dtype=np.float32) / 255.0
    height = gray.copy()
    # 水洼内取局部均值，避免水面出现泥土式高频法线。
    flat = np.array(
        Image.fromarray((height * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)),
        dtype=np.float32
    ) / 255.0
    height = height * (1.0 - puddle) + flat * puddle
    height += rng.normal(0, 0.006, height.shape) * (1.0 - puddle)
    gy, gx = np.gradient(height)
    strength = 1.7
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


def mean_std_edge(im: Image.Image) -> dict:
    """返回均值、灰度标准差和边缘梯度。"""
    rgb = np.array(im.convert("RGB"), dtype=np.float32)
    gray = np.array(im.convert("L"), dtype=np.float32)
    gx = np.abs(np.diff(gray, axis=1)).mean()
    gy = np.abs(np.diff(gray, axis=0)).mean()
    return {
        "mean": [round(float(x), 1) for x in rgb.reshape(-1, 3).mean(axis=0)],
        "std": round(float(gray.std()), 1),
        "edge": round(float((gx + gy) / 2.0), 1),
    }


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    albedo, puddle, centers = make_albedo()
    normal = make_normal(albedo, puddle)
    save_vtf(albedo, ASSETS / "wheat_stubble.vtf")
    save_vtf(normal, ASSETS / "wheat_stubble_n.vtf", normal=True)
    shutil.copy2(GAME / "materials" / "coord2map" / "wheat_stubble.vmt", ASSETS / "wheat_stubble.vmt")
    albedo.save(PREVIEW / "r111_stubble_new.png")
    normal.save(PREVIEW / "r111_stubble_new_n.png")
    print(f"ALBEDO={ASSETS / 'wheat_stubble.vtf'} {(ASSETS / 'wheat_stubble.vtf').stat().st_size}")
    print(f"NORMAL={ASSETS / 'wheat_stubble_n.vtf'} {(ASSETS / 'wheat_stubble_n.vtf').stat().st_size}")
    print(f"NEW={mean_std_edge(albedo)}")
    print(f"PUDDLE_COVERAGE={round(float(puddle.mean() * 100), 2)}% centers={centers}")


if __name__ == "__main__":
    main()
