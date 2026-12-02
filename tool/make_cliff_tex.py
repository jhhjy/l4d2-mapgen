"""生成 v22 自定义岩壁贴图：把 cavewallsa 压暗并偏冷，避免夜间岩壁发白。

原始 cavewallsa 是浅灰岩壁，在冷色月光下会亮成水泥墙。这里把它压到
原亮度的约 55%，再往蓝灰方向偏，保留裂隙细节，但让岩壁退回夜色里。
"""
from io import BytesIO
from pathlib import Path

from PIL import Image
import srctools.vpk
from srctools.vtf import VTF, ImageFormats, VTFFlags

VPK = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"
OUT = Path(r"maps\_ascent_assets\materials\nature")
OUT.mkdir(parents=True, exist_ok=True)

vpk = srctools.vpk.VPK(VPK)
src = VTF.read(BytesIO(vpk["materials/nature/rockwater.vtf"].read())).get().to_PIL().convert("RGB")
# rockwater 上半是苔藓、下半是岩层；只取下半，避免原图那条水平苔藓带。
w, h = src.size
src = src.crop((0, int(h * 0.55), w, h)).resize((512, 512), Image.LANCZOS)
# 转 90° 让残余层理变成竖向节理，正面看不再像一摞石板。
src = src.rotate(90, expand=True)
img = src.convert("RGBA")
px = img.load()
for y in range(img.height):
    for x in range(img.width):
        r, g, b, _ = px[x, y]
        # 压暗 + 保留岩石的棕绿，不要发白。
        px[x, y] = (int(r * 0.50), int(g * 0.56), int(b * 0.62), 255)

r, g, b, a = img.split()
raw = Image.merge("RGBA", (b, g, r, a)).tobytes()
vtf = VTF(512, 512, fmt=ImageFormats.BGRA8888,
          flags=(VTFFlags.NO_MIP | VTFFlags.NO_LOD | VTFFlags.EIGHTBITALPHA))
vtf.get().copy_from(raw, format=ImageFormats.BGRA8888)
out = BytesIO()
vtf.save(out, version=(7, 4))
(OUT / "ascent_cliff.vtf").write_bytes(out.getvalue())
img.save(OUT / "ascent_cliff_preview.png")
print("ascent_cliff.vtf", (OUT / "ascent_cliff.vtf").stat().st_size)
