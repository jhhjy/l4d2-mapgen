"""临时诊断天空盒：八条水平色带，用来确认天空贴图的上下方向。"""
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw
from srctools.vtf import VTF, ImageFormats, VTFFlags

OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_stripe_sky_assets\materials\skybox")
OUT.mkdir(parents=True, exist_ok=True)
VMT = """UnlitGeneric
{{
    $basetexture "skybox/mz_stripe{face}"
    $nofog 1
    $ignorez 1
}}
"""
img = Image.new("RGBA", (1024, 512))
d = ImageDraw.Draw(img)
colors = [(255, 0, 0), (255, 128, 0), (255, 255, 0), (0, 200, 0),
          (0, 200, 200), (0, 0, 255), (160, 0, 200), (255, 0, 255)]
for i, c in enumerate(colors):
    d.rectangle((0, i * 64, 1024, (i + 1) * 64 - 1), fill=(*c, 255))
for face in ("ft", "lf", "bk", "rt", "up", "dn"):
    vtf = VTF(img.width, img.height, fmt=ImageFormats.BGRA8888,
              flags=(VTFFlags.NO_MIP | VTFFlags.NO_LOD | VTFFlags.EIGHTBITALPHA))
    vtf.get().copy_from(img.tobytes(), format=ImageFormats.BGRA8888)
    out = BytesIO()
    vtf.save(out, version=(7, 4))
    (OUT / f"mz_stripe{face}.vtf").write_bytes(out.getvalue())
    (OUT / f"mz_stripe{face}.vmt").write_text(VMT.format(face=face), encoding="utf8")
print("ok")
