# -*- coding: utf-8 -*-
"""R244： metro_c2 站台边缘盲道钉材质（做旧版）。

只生成材质，不改 VMF/BSP：
- 512×512 无缝黄色盲道砖，较小圆点 + 脏污 + 局部磨平；
- VTF 7.4，VMT 使用 LightmappedGeneric，游戏内按世界 UV 平铺；
- 先输出预览，确认图案不是纯色/卡通泡泡纸。
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from srctools import vtf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map")
SRC_DIR = ROOT / "materials" / "coord2map"
OUT_VTF = SRC_DIR / "metro_tactile_yellow.vtf"
OUT_VMT = SRC_DIR / "metro_tactile_yellow.vmt"
PREVIEW = ROOT / "reports" / "r244_metro_tactile_preview.png"
AUDIT = ROOT / "reports" / "r244_metro_tactile_material.json"

SIZE = 512
SPACING = 32
RADIUS = 7


def build_texture() -> Image.Image:
    """生成无缝盲道钉贴图：暗土黄底、较小圆点、局部磨平与油污。"""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    base = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    # 比上一版明显更暗、更灰，避免荧光塑料黄。
    base[..., 0] = 146.0
    base[..., 1] = 108.0
    base[..., 2] = 38.0

    # 可平铺低频脏污。
    noise = (
        np.sin(xx * 2 * np.pi / 64.0 + 0.3) * 0.5
        + np.sin(yy * 2 * np.pi / 96.0 + 1.1) * 0.5
        + np.sin((xx + yy) * 2 * np.pi / 128.0) * 0.35
    )
    noise = (noise / 1.35 + 1.0) / 2.0
    grit = 0.70 + 0.30 * noise
    base *= grit[..., None]

    rng = np.random.default_rng(2442)
    # 大块深色水渍/鞋印。
    for _ in range(120):
        cx, cy = rng.integers(0, SIZE, size=2)
        r = int(rng.integers(4, 22))
        strength = float(rng.uniform(0.03, 0.16))
        mask = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
        base[mask] *= (1.0 - strength)

    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    starts = SPACING // 2
    dot_count = 0
    for gy in range(starts, SIZE, SPACING):
        for gx in range(starts, SIZE, SPACING):
            dot_count += 1
            wear = float(rng.uniform(0.55, 1.0))
            # 少量圆点被踩平/磨掉，保留暗色底座，不再高亮。
            if wear < 0.64:
                draw.ellipse(
                    (gx - RADIUS, gy - RADIUS, gx + RADIUS, gy + RADIUS),
                    fill=(96, 72, 26, 190),
                )
                continue
            # 外圈阴影
            draw.ellipse(
                (gx - RADIUS, gy - RADIUS, gx + RADIUS, gy + RADIUS),
                fill=(76, 55, 16, 150),
            )
            # 凸起主体：亮度随单个圆点磨损变化。
            body = (
                int(170 * wear),
                int(128 * wear),
                int(40 * wear),
                255,
            )
            draw.ellipse(
                (gx - RADIUS + 1, gy - RADIUS + 1, gx + RADIUS - 1, gy + RADIUS - 1),
                fill=body,
            )
            # 弱高光，避免每个点都像塑料泡。
            hi = int(200 * wear)
            draw.arc(
                (gx - RADIUS + 2, gy - RADIUS + 1, gx + RADIUS - 2, gy + RADIUS - 2),
                195, 320, fill=(hi, int(hi * 0.82), int(hi * 0.35), 170), width=1,
            )

    # 细裂纹和拖痕：沿随机方向划几道暗线。
    for _ in range(26):
        x0, y0 = rng.integers(0, SIZE, size=2)
        length = int(rng.integers(18, 90))
        angle = float(rng.uniform(0, np.pi * 2))
        x1 = int(x0 + length * np.cos(angle))
        y1 = int(y0 + length * np.sin(angle))
        draw.line((x0, y0, x1, y1), fill=(56, 42, 14, int(rng.integers(40, 100))), width=1)

    # 轻微模糊压掉数字硬边，但保留圆点轮廓。
    img = img.filter(ImageFilter.GaussianBlur(0.45))

    arr = np.asarray(img).astype(np.float32)
    arr *= (0.84 + 0.16 * noise[..., None])
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def main() -> int:
    SRC_DIR.mkdir(parents=True, exist_ok=True)
    GAME_MAT.mkdir(parents=True, exist_ok=True)
    img = build_texture()
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    img.save(PREVIEW)

    rgba = np.concatenate(
        [np.asarray(img), np.full((SIZE, SIZE, 1), 255, dtype=np.uint8)], axis=2
    )
    tex = vtf.VTF(SIZE, SIZE, version=(7, 4))
    frame = tex.get()
    frame.copy_from(rgba.tobytes())
    tex.compute_mipmaps()
    with OUT_VTF.open("wb") as fh:
        tex.save(fh, version=(7, 4))

    OUT_VMT.write_text(
        '"LightmappedGeneric"\n'
        '{\n'
        '\t"$basetexture" "coord2map/metro_tactile_yellow"\n'
        '\t"$surfaceprop" "concrete"\n'
        '\t"$phong" "1"\n'
        '\t"$phongexponent" "12"\n'
        '\t"$phongboost" "0.08"\n'
        '\t"$phongfresnelranges" "[0.02 0.06 0.16]"\n'
        '}\n',
        encoding="utf-8",
    )

    for src in (OUT_VTF, OUT_VMT):
        dst = GAME_MAT / src.name
        dst.write_bytes(src.read_bytes())

    audit = {
        "round": "R244",
        "material": "coord2map/metro_tactile_yellow",
        "texture": {
            "bytes": OUT_VTF.stat().st_size,
            "size": [SIZE, SIZE],
            "format": "VTF 7.4 BGRA8888 + mipmaps",
            "preview": str(PREVIEW),
        },
        "vmt": {
            "bytes": OUT_VMT.stat().st_size,
            "shader": "LightmappedGeneric",
            "surfaceprop": "concrete",
        },
        "game_copy": {
            "vmt": str(GAME_MAT / OUT_VMT.name),
            "vtf": str(GAME_MAT / OUT_VTF.name),
        },
        "dots": {
            "spacing_px": SPACING,
            "radius_px": RADIUS,
            "count_per_axis": SIZE // SPACING,
            "worn_fraction": "wear<0.64 视为踩平/磨掉",
        },
    }
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
