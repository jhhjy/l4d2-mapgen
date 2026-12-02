"""从 pak01 提取 L4D2 全部天空盒的 up 面，拼成预览图，选一个真正白昼的 sky。"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image
from srctools.vpk import VPK
from srctools.vtf import VTF

ROOT = Path(__file__).resolve().parent.parent
PAK = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk")
OUT = ROOT / "references" / "sky_preview"
SKIES = [
    "sky_l4d_c1_1_",
    "sky_l4d_c1_2_",
    "sky_l4d_c2m1_",
    "sky_l4d_c4m1_",
    "sky_l4d_c4m4_",
    "sky_l4d_c5_1_",
    "sky_l4d_night02_",
    "sky_l4d_predawn02_",
]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    faces = []
    with VPK(PAK) as pak:
        for sky in SKIES:
            name = f"materials/skybox/{sky}hdrup.vtf"
            try:
                data = pak[name].read()
            except KeyError:
                print("missing", name)
                continue
            vtf = VTF.read(BytesIO(data))
            im = vtf.get(mipmap=0, side=None).to_PIL()
            im.thumbnail((512, 512))
            faces.append((sky, im))
    if not faces:
        return 1
    w = max(im.width for _, im in faces)
    h = max(im.height for _, im in faces)
    sheet = Image.new("RGB", (w * 4, (h + 30) * 2), (30, 30, 30))
    from PIL import ImageDraw
    d = ImageDraw.Draw(sheet)
    for i, (sky, im) in enumerate(faces):
        x, y = (i % 4) * w, (i // 4) * (h + 30)
        sheet.paste(im.convert("RGB"), (x, y))
        d.text((x + 6, y + h + 6), sky, fill=(255, 255, 255))
    sheet.save(OUT / "sky_up_compare.jpg", quality=90)
    print("saved", OUT / "sky_up_compare.jpg", sheet.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
