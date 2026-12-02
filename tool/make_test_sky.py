"""临时诊断天空盒：纯洋红，用来确认自定义天空是否真的被引擎加载。"""
from io import BytesIO
from pathlib import Path
from PIL import Image
from srctools.vtf import VTF, ImageFormats, VTFFlags

OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_test_sky_assets\materials\skybox")
OUT.mkdir(parents=True, exist_ok=True)
VMT = """UnlitGeneric
{{
    $basetexture "skybox/mz_test{face}"
    $nofog 1
    $ignorez 1
}}
"""
img = Image.new("RGBA", (1024, 512), (255, 0, 255, 255))
for face in ("ft", "lf", "bk", "rt", "up", "dn"):
    vtf = VTF(img.width, img.height, fmt=ImageFormats.BGRA8888,
              flags=(VTFFlags.NO_MIP | VTFFlags.NO_LOD | VTFFlags.EIGHTBITALPHA))
    vtf.get().copy_from(img.tobytes(), format=ImageFormats.BGRA8888)
    out = BytesIO()
    vtf.save(out, version=(7, 4))
    (OUT / f"mz_test{face}.vtf").write_bytes(out.getvalue())
    (OUT / f"mz_test{face}.vmt").write_text(VMT.format(face=face), encoding="utf8")
print("ok")
