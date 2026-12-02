"""生成 env_projectedtexture 用的径向光斑 cookie（VTF + VMT）。

白色中心、透明边缘；VMT 用 UnlitGeneric + $additive，
让投影光只加亮、不挡原画面。
"""
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
from srctools.vtf import VTF, ImageFormats, VTFFlags

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "maps" / "_lightcookie" / "materials" / "effects"
OUT.mkdir(parents=True, exist_ok=True)
SIZE = 256


def main():
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    cx = cy = (SIZE - 1) / 2
    r = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / (SIZE / 2)
    alpha = np.clip(1.0 - r, 0, 1) ** 1.6
    rgb = np.full((SIZE, SIZE, 3), 255, dtype=np.uint8)
    a = (alpha * 255).astype(np.uint8)
    img = Image.fromarray(np.dstack([rgb, a]), "RGBA")
    b, g, rr, aa = img.split()
    raw = Image.merge("RGBA", (b, g, rr, aa)).tobytes()
    vtf = VTF(SIZE, SIZE, fmt=ImageFormats.BGRA8888,
              flags=(VTFFlags.NO_MIP | VTFFlags.NO_LOD | VTFFlags.EIGHTBITALPHA))
    vtf.get().copy_from(raw, format=ImageFormats.BGRA8888)
    out = BytesIO()
    vtf.save(out, version=(7, 4))
    (OUT / "mz_lightcookie.vtf").write_bytes(out.getvalue())
    (OUT / "mz_lightcookie.vmt").write_text(
        'UnlitGeneric\n{\n    $basetexture "effects/mz_lightcookie"\n    $additive 1\n    $ignorez 1\n}\n',
        encoding="utf8",
    )
    img.save(ROOT / "reports" / "theme_sky_preview" / "mz_lightcookie.png")
    print("OK", OUT / "mz_lightcookie.vtf")


if __name__ == "__main__":
    main()
