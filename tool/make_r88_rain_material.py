# -*- coding: utf-8 -*-
"""R88 自制细雨丝材质：把 func_precipitation 的白色粗划线换成半透明细线。

产物：
  maps/r88_weather_pack/materials/particle/rain_r88.vtf
  maps/r88_weather_pack/materials/particle/rain.vmt
  maps/r88_weather_pack/materials/particle/rain_streak.vmt
随后用 vpk.exe 打包成 addons/r88_weather.vpk。
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image
from srctools.vtf import ImageFormats, VTFFlags, VTF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "maps" / "r88_weather_pack"
W, H = 32, 128


def make_texture() -> Image.Image:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    for y in range(8, H - 8):
        t = (y - 8) / (H - 16)
        # 头尾收尖，中间最实；整体很细，避免纸片感
        taper = math.sin(math.pi * t) ** 0.7
        cx = W / 2 + (t - 0.5) * 2.0
        alpha = int(150 * taper)
        for dx in (-1, 0, 1):
            x = int(round(cx)) + dx
            if 0 <= x < W:
                a = alpha if dx == 0 else int(alpha * 0.35)
                px[x, y] = (178, 196, 214, a)
    return img


def main() -> None:
    mat_dir = OUT / "materials" / "particle"
    mat_dir.mkdir(parents=True, exist_ok=True)
    img = make_texture()
    vtf = VTF(W, H, fmt=ImageFormats.RGBA8888,
              flags=VTFFlags.CLAMP_S | VTFFlags.CLAMP_T | VTFFlags.NO_MIP)
    vtf.get().copy_from(img.tobytes(), format=ImageFormats.RGBA8888)
    out_vtf = mat_dir / "rain_r88.vtf"
    with out_vtf.open("wb") as f:
        # L4D2 只认到 VTF 7.4；srctools 默认写 7.5 会被引擎判为 invalid minor version。
        vtf.save(f, version=(7, 4))

    body = '''UnlitGeneric
{
	$basetexture "particle/rain_r88"
	$translucent 1
	$vertexalpha 1
	$vertexcolor 1
	$alpha 0.40
	$additive 0
	$ignorez 1
	$nocull 1
	$splinetype 2
	$depthblend 0
}
'''
    for name in ("rain.vmt", "rain_streak.vmt"):
        (mat_dir / name).write_text(body, encoding="utf-8")
    print("texture", mat_dir / "rain_r88.vtf", (mat_dir / "rain_r88.vtf").stat().st_size)


if __name__ == "__main__":
    main()
