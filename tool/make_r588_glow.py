# -*- coding: utf-8 -*-
# R589b 修正 glow_soft：RGB 通道本身做径向白→黑渐变（additive 模式读 RGB 而非 alpha），
#         alpha 同步渐变；$spriteorientation 必须为引擎枚举值 vp_parallel（官方 light_glow* 同款），
#         否则控制台报 "error with $spriteOrientation" 且朝向行为未定义。
from pathlib import Path
import numpy as np
from PIL import Image
from srctools.vtf import VTF, ImageFormats, VTFFlags
REPO_MAT = Path(r"D:\L4D2_Work\repo\materials\coord2map")
GAME_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map")
N = 128
def make_glow() -> Image.Image:
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    c = (N - 1) / 2.0
    r = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / (N / 2.0)
    core = np.exp(-(r / 0.34) ** 2)
    edge = np.clip(1.0 - r ** 2, 0.0, 1.0) ** 1.6
    g = np.clip(core * edge, 0.0, 1.0)
    rgb = np.stack([g, g, g], axis=-1)
    rgba = np.concatenate([rgb, g[:, :, None]], axis=-1)
    return Image.fromarray((rgba * 255.0 + 0.5).astype(np.uint8), "RGBA")
def write_vtf_rgba(path: Path, img: Image.Image) -> None:
    w, h = img.size
    vtf = VTF(w, h, version=(7, 4), fmt=ImageFormats.RGBA8888, bump_scale=1.0)
    vtf.flags |= VTFFlags.EIGHTBITALPHA
    frame = vtf.get()
    frame.copy_from(img.tobytes(), ImageFormats.RGBA8888)
    vtf.compute_mipmaps()
    with path.open("wb") as f:
        vtf.save(f)
img = make_glow()
for d in (REPO_MAT, GAME_MAT):
    write_vtf_rgba(d / "glow_soft.vtf", img)
    (d / "glow_soft.vmt").write_text(
        "// R589 霓虹光晕：env_sprite 专用 Sprite 材质（RGB 径向渐变 + $additive；vp_parallel）\n"
        '"Sprite"\n'
        "{\n"
        '\t"$basetexture" "coord2map/glow_soft"\n'
        '\t"$spriteorientation" "vp_parallel"\n'
        '\t"$spriteorigin" "[0.5 0.5]"\n'
        '\t"$additive" "1"\n'
        '\t"$nofog" "1"\n'
        "}\n", encoding="utf-8")
print("glow_soft v2 written")
