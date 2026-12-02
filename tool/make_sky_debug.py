"""临时调试：给六个天空面各涂一个纯色，确认游戏里到底显示哪一面。
ft=红, bk=绿, lf=蓝, rt=黄, up=洋红, dn=黑。
"""
from io import BytesIO
from pathlib import Path
from PIL import Image
from srctools.vtf import VTF, ImageFormats, VTFFlags

OUT = Path(r"maps\_ascent_assets\materials\skybox")
OUT.mkdir(parents=True, exist_ok=True)
COLORS = {
    "ft": (220, 20, 20), "bk": (20, 220, 20), "lf": (20, 20, 220),
    "rt": (220, 220, 20), "up": (220, 20, 220), "dn": (0, 0, 0),
}
VMT = """sky
{{
    $basetexture "skybox/{name}"
    $hdrbasetexture "skybox/{name}"
    $nofog 1
    $ignorez 1
    $basetexturetransform "center 0 0 scale 1 2 rotate 0 translate 0 0"
}}
"""

for face, col in COLORS.items():
    w = h = 512 if face in ("up", "dn") else 0
    w = h = 512 if face in ("up", "dn") else 512
    h = 512 if face in ("up", "dn") else 256
    img = Image.new("RGBA", (w, h), (col[0], col[1], col[2], 255))
    r, g, b, a = img.split()
    raw = Image.merge("RGBA", (b, g, r, a)).tobytes()
    vtf = VTF(w, h, fmt=ImageFormats.BGRA8888,
              flags=(VTFFlags.NO_MIP | VTFFlags.NO_LOD | VTFFlags.CLAMP_S
                     | VTFFlags.CLAMP_T | VTFFlags.EIGHTBITALPHA))
    vtf.get().copy_from(raw, format=ImageFormats.BGRA8888)
    out = BytesIO()
    vtf.save(out, version=(7, 4))
    name = f"maze_ascent_night{face}"
    (OUT / f"{name}.vtf").write_bytes(out.getvalue())
    (OUT / f"{name}.vmt").write_text(VMT.format(name=name), encoding="utf8")
    print(face, col)
