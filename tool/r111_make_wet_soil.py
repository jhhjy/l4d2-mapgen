# -*- coding: utf-8 -*-
"""R111：生成 wheat_c1 湿泥平台材质 wheat_soil（albedo + normal）。
与 wheat_stubble 同属湿田材质组；512×512、DXT1/DXT5、VTF 7.4。
"""
from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from srctools.vtf import VTF, ImageFormats, VTFFlags

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
ASSETS = ROOT / "maps" / "r111_wheat_soil_assets" / "materials" / "coord2map"
PREVIEW = ROOT / "reports"
SIZE = 512
rng = np.random.default_rng(20261128)


def periodic_noise(max_freq: int, count: int, amp: float) -> np.ndarray:
    """可平铺低频噪声，降低 3.25m 贴图周期的重复感。"""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    out = np.zeros((SIZE, SIZE), dtype=np.float32)
    for _ in range(count):
        fx, fy = int(rng.integers(1, max_freq + 1)), int(rng.integers(1, max_freq + 1))
        phase = float(rng.uniform(0, 2 * np.pi))
        out += float(rng.uniform(0.35, 1.0)) * np.sin(2 * np.pi * (fx * xx + fy * yy) + phase)
    out -= out.mean()
    out /= max(1e-6, out.std())
    return out * amp


def puddle_mask() -> tuple[np.ndarray, list[tuple[int, int]]]:
    """三处小浅水洼；按 0.25 的 UV 缩放，约 0.15–0.3m。"""
    mask = Image.new("L", (SIZE, SIZE), 0)
    d = ImageDraw.Draw(mask)
    centers = []
    for _ in range(3):
        cx = int(rng.integers(42, SIZE - 42))
        cy = int(rng.integers(42, SIZE - 42))
        rx = int(rng.integers(16, 31))
        ry = int(rng.integers(9, 18))
        centers.append((cx, cy))
        pts = []
        for i in range(18):
            ang = 2 * np.pi * i / 18
            wob = float(rng.uniform(0.82, 1.08))
            pts.append((cx + rx * wob * np.cos(ang), cy + ry * 1.25 * wob * np.sin(ang)))
        d.polygon(pts, fill=255)
    mask = np.array(mask.filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32) / 255.0
    return np.clip(mask * 1.35, 0, 1), centers


def make_albedo() -> tuple[Image.Image, np.ndarray, list[tuple[int, int]]]:
    """湿泥平台：只做湿土、细碎石和极少量碎秸秆，不积水。"""
    base = np.array([47.0, 39.0, 29.0], dtype=np.float32)
    arr = np.ones((SIZE, SIZE, 3), dtype=np.float32) * base
    arr += (periodic_noise(5, 12, 4.2) + periodic_noise(17, 14, 2.0) +
            rng.normal(0, 1.5, (SIZE, SIZE)))[:, :, None]
    arr[:, :, 0] += 2.0
    arr[:, :, 2] -= 1.0
    # 大块压实/潮斑，边缘不硬切。
    damp = np.clip(periodic_noise(8, 8, 1.0), 0, None)
    arr -= damp[:, :, None] * np.array([4.5, 3.8, 2.6], dtype=np.float32)

    # 高台不铺水洼；本轮低洼水只在 wheat_stubble 田面。
    puddle = np.zeros((SIZE, SIZE), dtype=np.float32)
    centers: list[tuple[int, int]] = []

    # 细泥点、少量碎石、极少量暗色碎秸秆；避免满地发光碎屑。
    speck = rng.random((SIZE, SIZE)) < 0.0045
    arr[speck] -= rng.uniform(4, 10, speck.sum())[:, None]
    pebble = rng.random((SIZE, SIZE)) < 0.0015
    arr[pebble] = np.array([66.0, 58.0, 47.0]) + rng.normal(0, 5, (pebble.sum(), 3))
    straw = rng.random((SIZE, SIZE)) < 0.0007
    arr[straw] = np.array([92.0, 77.0, 48.0]) + rng.normal(0, 5, (straw.sum(), 3))

    im = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(0.3))
    return im, puddle, centers


def make_normal(albedo: Image.Image, puddle: np.ndarray) -> Image.Image:
    """水洼压平，泥面保留轻微起伏。"""
    gray = np.array(albedo.convert("L"), dtype=np.float32) / 255.0
    flat = np.array(
        Image.fromarray((gray * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)),
        dtype=np.float32
    ) / 255.0
    height = gray * (1.0 - puddle) + flat * puddle
    height += rng.normal(0, 0.005, height.shape) * (1.0 - puddle)
    gy, gx = np.gradient(height)
    strength = 1.5
    nx, ny, nz = -gx * strength, -gy * strength, np.ones_like(gx)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / length, ny / length, nz / length
    rgb = np.stack([(nx * 0.5 + 0.5) * 255, (ny * 0.5 + 0.5) * 255, (nz * 0.5 + 0.5) * 255], axis=2)
    return Image.fromarray(rgb.clip(0, 255).astype(np.uint8), "RGB")


def save_vtf(im: Image.Image, path: Path, normal: bool = False) -> None:
    """albedo 用 DXT1；法线用带 NORMAL 标志的 DXT5。"""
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


def stats(im: Image.Image) -> dict:
    rgb = np.array(im.convert("RGB"), dtype=np.float32)
    gray = np.array(im.convert("L"), dtype=np.float32)
    gx = np.abs(np.diff(gray, axis=1)).mean()
    gy = np.abs(np.diff(gray, axis=0)).mean()
    return {"mean": [round(float(x), 1) for x in rgb.reshape(-1, 3).mean(axis=0)],
            "std": round(float(gray.std()), 1), "edge": round(float((gx + gy) / 2.0), 1)}


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    albedo, puddle, centers = make_albedo()
    normal = make_normal(albedo, puddle)
    save_vtf(albedo, ASSETS / "wheat_soil.vtf")
    save_vtf(normal, ASSETS / "wheat_soil_n.vtf", normal=True)
    shutil.copy2(GAME / "materials" / "coord2map" / "wheat_soil.vmt", ASSETS / "wheat_soil.vmt")
    albedo.save(PREVIEW / "r111_soil_new.png")
    normal.save(PREVIEW / "r111_soil_new_n.png")
    print(f"ALBEDO={ASSETS / 'wheat_soil.vtf'} {(ASSETS / 'wheat_soil.vtf').stat().st_size}")
    print(f"NORMAL={ASSETS / 'wheat_soil_n.vtf'} {(ASSETS / 'wheat_soil_n.vtf').stat().st_size}")
    print(f"NEW={stats(albedo)}")
    print(f"PUDDLE_COVERAGE={round(float(puddle.mean() * 100), 2)}% centers={centers}")


if __name__ == "__main__":
    main()
