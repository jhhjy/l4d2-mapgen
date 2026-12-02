"""从 nature/cavewallsa 生成主峰专用岩壁与法线图。

cavewallsa 本身是灰色裂隙岩，但原图偏亮，夜晚环境光下会发米黄；
这里降亮度、降饱和、轻微加对比，再生成一张切线空间法线图。
v25：基色直接用 1024 原图，不再缩到 512；细节明显更锐。
"""
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps
import numpy as np
import srctools.vpk
import srctools.vtf
from srctools.vtf import VTF, ImageFormats

VPK = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"
OUT = Path(r"maps\_ascent_assets\materials\nature")
OUT.mkdir(parents=True, exist_ok=True)
NAME = "ascent_cliff22"


def make_normal(img):
    """从岩壁亮度生成切线空间法线图，让裂隙在灯光下有真实凹凸。"""
    gray = np.asarray(img.convert("L").filter(ImageFilter.GaussianBlur(1.2)),
                       dtype=np.float32) / 255.0
    dy, dx = np.gradient(gray * 1.4)
    nx, ny, nz = -dx, -dy, np.ones_like(gray)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / length, ny / length, nz / length
    rgb = np.stack((nx * 0.5 + 0.5, ny * 0.5 + 0.5,
                    nz * 0.5 + 0.5), axis=-1)
    return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), "RGB")


def save_vtf(img, path, name):
    """把 PIL 图存成 BGRA8888 的 VTF。"""
    r, g, b, a = img.split()
    raw = Image.merge("RGBA", (b, g, r, a)).tobytes()
    vtf = VTF(img.width, img.height, fmt=ImageFormats.BGRA8888)
    vtf.get().copy_from(raw, format=ImageFormats.BGRA8888)
    vtf.compute_mipmaps()
    out = BytesIO()
    vtf.save(out, version=(7, 4))
    path.write_bytes(out.getvalue())
    print(name, img.size, path.stat().st_size)


def main():
    pak = srctools.vpk.VPK(VPK)
    src = next(x for x in pak if x.name == "materials/nature/cavewallsa.vtf")
    vtf_src = srctools.vtf.VTF.read(BytesIO(src.read()))
    img = vtf_src.get().to_PIL().convert("RGB")
    # 直接转灰度：cavewallsa 自带的红褐斑在夜里非常跳，转灰后只保留裂隙明暗，
    # 颜色交给火光/月光去染，整面岩壁不会再出现锈红色块。
    img = ImageOps.grayscale(img).convert("RGB")
    img = ImageEnhance.Brightness(img).enhance(0.78)
    img = ImageEnhance.Contrast(img).enhance(1.12)
    # 轻微锐化，1024 的裂隙在近景才立得住。
    img = img.filter(ImageFilter.UnsharpMask(radius=1.6, percent=55, threshold=3))
    # 极轻的暖灰偏色，避免纯灰看起来像水泥。
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b = px[x, y]
            px[x, y] = (int(r * 1.02), int(g * 0.98), int(b * 0.93))
    img = img.convert("RGBA")
    img.save(OUT / f"{NAME}_preview.png")

    normal = make_normal(img).resize((512, 512), Image.LANCZOS)
    normal.save(OUT / f"{NAME}_normal_preview.png")

    save_vtf(img, OUT / f"{NAME}.vtf", NAME)
    save_vtf(normal.convert("RGBA"), OUT / f"{NAME}_normal.vtf", NAME + "_normal")
    (OUT / f"{NAME}.vmt").write_text(
        '"VertexLitGeneric"\n{\n'
        f'    "$basetexture" "nature/{NAME}"\n'
        f'    "$bumpmap" "nature/{NAME}_normal"\n'
        '    "$surfaceprop" "rock"\n}\n',
        encoding="utf8",
    )
    (OUT / f"{NAME}_side.vmt").write_text(
        '"VertexLitGeneric"\n{\n'
        f'    "$basetexture" "nature/{NAME}"\n'
        '    "$surfaceprop" "rock"\n}\n',
        encoding="utf8",
    )
    (OUT / f"{NAME}_bg.vmt").write_text(
        '"VertexLitGeneric"\n{\n'
        f'    "$basetexture" "nature/{NAME}"\n'
        '    "$color2" "[0.52 0.55 0.62]"\n'
        '    "$surfaceprop" "rock"\n}\n',
        encoding="utf8",
    )


if __name__ == "__main__":
    main()
