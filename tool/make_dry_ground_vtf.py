"""生成麦田专用的枯草地面贴图 `wheat/ground_drygrass`。

思路：保留 ground_grass02 的草丛明暗细节，把颜色重映射到干草/黄沙色，
避免直接把田缘换成纯 dirt 后变成一片白灰色砂石。
输出：
- tool/generated/materials/wheat/ground_drygrass.vtf
- tool/generated/materials/wheat/ground_drygrass.vmt
- reports/walk_run/ground_drygrass_preview.png
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image
from srctools import vtf

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "reports" / "walk_run" / "ground_grass02.png"
OUT_DIR = ROOT / "tool" / "generated" / "materials" / "wheat"
PREVIEW = ROOT / "reports" / "walk_run" / "ground_drygrass_preview.png"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rgb = np.asarray(Image.open(SRC).convert("RGB"), dtype=np.float32)
    h, w = rgb.shape[:2]

    # 用亮度保留草叶细节；暗部压成湿土，中间是干草秆，亮部是晒白的草尖。
    lum = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114) / 255.0
    lum = np.clip(lum, 0, 1)[..., None]
    shadow = np.array([92, 74, 48], dtype=np.float32)
    mid = np.array([164, 138, 92], dtype=np.float32)
    high = np.array([224, 204, 162], dtype=np.float32)
    out = shadow[None, None, :] + (mid - shadow)[None, None, :] * np.clip(lum / 0.58, 0, 1)
    out = out + (high - mid)[None, None, :] * np.clip((lum - 0.58) / 0.42, 0, 1)

    # 保留 12% 原色，让草丛里还有一点点绿意，不至于变成纯沙。
    out = out * 0.88 + rgb * 0.12
    out = np.clip(out, 0, 255).astype(np.uint8)
    rgba = np.concatenate([out, np.full((h, w, 1), 255, dtype=np.uint8)], axis=2)

    Image.fromarray(out, "RGB").save(PREVIEW)

    tex = vtf.VTF(w, h, version=(7, 4))
    frame = tex.get()
    frame.copy_from(rgba.tobytes())
    tex.compute_mipmaps()
    out_vtf = OUT_DIR / "ground_drygrass.vtf"
    with out_vtf.open("wb") as fh:
        tex.save(fh, version=(7, 4))

    (OUT_DIR / "ground_drygrass.vmt").write_text(
        '"LightmappedGeneric"\n'
        '{\n'
        '\t"$basetexture" "wheat/ground_drygrass"\n'
        '\t"$surfaceprop" "dirt"\n'
        '}\n',
        encoding="utf-8",
    )
    print("wrote", out_vtf, out_vtf.stat().st_size, "B")
    print("wrote", PREVIEW)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
