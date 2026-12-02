# -*- coding: utf-8 -*-
"""第61轮：生成自定义「苍白尘霾」天空盒六面。

参考片天空是低饱和的乳白/灰黄，不是 L4D2 原版 c1 的偏蓝天空。
这里用程序化云层生成 6 个 256×256 面，输出到 tool/generated/r61_sky。
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from srctools.vtf import VTF

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tool" / "generated" / "r61_sky" / "materials" / "skybox"
PREVIEW = ROOT / "reports" / "walk_run" / "r61_sky_preview.jpg"
OUT.mkdir(parents=True, exist_ok=True)

SIZE = 256
SKYNAME = "sky_r61_pale2_hdr"
FACES = ("up", "dn", "lf", "rt", "bk", "ft")

rng = np.random.default_rng(20261126)


def smooth_noise(size: int, scale: int) -> np.ndarray:
    """低频随机噪声 + 高斯模糊，模拟柔和的尘云。"""
    small = rng.random((max(8, size // scale), max(8, size // scale))).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8), "L").resize((size, size), Image.Resampling.BICUBIC)
    im = im.filter(ImageFilter.GaussianBlur(radius=max(1, size // 64)))
    return np.asarray(im, dtype=np.float32) / 255.0


def face_image(face: str) -> Image.Image:
    """生成无接缝的乳白/暖黄尘霾天空面。

    关键：侧立面只做「随高度变化」的渐变与薄雾，不再叠加二维随机云。
    二维云在不同面之间边界不连续，实机会出现笔直的竖向接缝；
    一维渐变可以保证六个面在公共边上颜色完全一致。
    """
    yy = np.linspace(0.0, 1.0, SIZE, dtype=np.float32)[:, None]
    if face == "up":
        # 天顶只比侧立面上缘略亮一点，保证与侧立面的上边无缝。
        top = np.array([190, 188, 176], dtype=np.float32)
        bottom = np.array([188, 185, 170], dtype=np.float32)
    elif face == "dn":
        top = np.array([110, 104, 92], dtype=np.float32)
        bottom = np.array([92, 86, 76], dtype=np.float32)
    else:
        # 顶部灰白偏暖，地平线乳白偏黄，整体压掉蓝色。
        top = np.array([188, 185, 170], dtype=np.float32)
        bottom = np.array([230, 223, 201], dtype=np.float32)

    base = top[None, None, :] + (bottom - top)[None, None, :] * np.clip(yy[..., None] * 1.18, 0, 1)
    base = np.broadcast_to(base, (SIZE, SIZE, 3)).copy()

    if face == "dn":
        arr = np.broadcast_to(base, (SIZE, SIZE, 3)).copy()
    else:
        # 地平线附近加一层薄雾，模拟空气透视；只随高度变化，不产生横向接缝。
        haze = np.clip((yy - 0.42) / 0.58, 0, 1)[..., None]
        haze_col = np.array([236, 229, 208], dtype=np.float32)[None, None, :]
        arr = base * (1 - haze * 0.38) + haze_col * (haze * 0.38)
        # 极轻的竖向明暗带，模拟尘霾层，幅度限制在 ±2，避免出现横向条纹。
        band = np.sin(yy * 6.0 * np.pi + 0.7)[..., None]
        arr = arr + band * 2.0

    arr = np.clip(arr, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


def save_vtf(im: Image.Image, path: Path) -> None:
    rgba = im.convert("RGBA")
    tex = VTF(SIZE, SIZE, version=(7, 4))
    tex.get().copy_from(rgba.tobytes())
    tex.compute_mipmaps()
    with path.open("wb") as fh:
        tex.save(fh, version=(7, 4))
    print("wrote", path, path.stat().st_size, "B")


def main() -> int:
    previews = []
    for face in FACES:
        im = face_image(face)
        save_vtf(im, OUT / f"{SKYNAME}{face}.vtf")
        (OUT / f"{SKYNAME}{face}.vmt").write_text(
            'UnlitGeneric\n'
            '{\n'
            f'\t"$basetexture" "skybox/{SKYNAME}{face}"\n'
            '\t"$nofog" 1\n'
            '\t"$ignorez" 1\n'
            '}\n',
            encoding="utf-8",
        )
        previews.append((face, im))

    sheet = Image.new("RGB", (SIZE * 3, SIZE * 2), (30, 30, 30))
    for i, (face, im) in enumerate(previews):
        sheet.paste(im, ((i % 3) * SIZE, (i // 3) * SIZE))
    sheet.save(PREVIEW, quality=92)
    print("wrote", PREVIEW)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
