# -*- coding: utf-8 -*-
"""
R572 城市广场石材：程序化生成两套 1024² 现代石材地面（PNG → VTF + VMT）。
- ground_plaza_city：冷灰花岗岩大板（4×4 板，4px 深缝），广场主材，替换原来的红砖/烟熏砖人行道。
- ground_plaza_city_b：暖灰小规格铺石（8×8 板，2px 细缝），人行道次材，给广场做干净的两级铺装层次。
口径：未压缩 BGR888（沿用 R566 r566_ground_to_vtf.py 的写 VTF 方式），无 bump，哑光。
输出：repo/materials/coord2map/*.{vtf,vmt} 并镜像到游戏目录。
"""
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from srctools.vtf import VTF, VTFFlags, ImageFormats

REPO_MAT = Path(r"D:\L4D2_Work\repo\materials\coord2map")
GAME_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map")
PREVIEW_DIR = Path(r"D:\L4D2_Work\_r572\preview")

SIZE = 1024

# 材质名 -> (网格数, 基准灰度, 种子, 冷暖偏移, 缝宽, 缝色, 高光侧灰度)
# 【R578】实拍 far_e / far_se2 广场过曝 26–52% 且偏奶油色：基准灰度 150/166 → 104/112，
#   冷暖偏移改负（冷灰蓝调），高光侧同步压暗，让冷灰花岗岩在正午光照下回到中灰（目标实拍亮度 110–140）。
VARIANTS = {
    "ground_plaza_city": (4, 104.0, 572, -7.0, 4, (46, 48, 52), 128),
    "ground_plaza_city_b": (8, 112.0, 573, -6.0, 2, (56, 58, 62), 132),
}


def build_image(grid: int, base_level: float, seed: int, warm_bias: float, seam: int, seam_col, hi: int) -> Image.Image:
    rng = np.random.default_rng(seed)
    cell = SIZE // grid
    arr = np.zeros((SIZE, SIZE, 3), np.float32)

    # 1) 逐块板底色：冷/暖灰石材基调，每块轻微明度与冷暖浮动
    for gy in range(grid):
        for gx in range(grid):
            base = base_level + rng.uniform(-9, 9)
            warm = warm_bias + rng.uniform(-3.5, 3.5)
            col = np.array([base + warm, base + 1.0, base + 4.0 - warm * 0.6], np.float32)
            arr[gy * cell:(gy + 1) * cell, gx * cell:(gx + 1) * cell] = col

    # 2) 细粒花岗岩噪点：像素级颗粒 + 低频云斑（±3，只做石材色差，不做烟熏脏感）
    grain = rng.normal(0, 4.2, (SIZE, SIZE, 1)).astype(np.float32)
    arr += grain
    low = rng.normal(0, 1, (SIZE // 32, SIZE // 32)).astype(np.float32)
    low = np.asarray(Image.fromarray(low).resize((SIZE, SIZE), Image.BICUBIC), np.float32)
    arr += low[..., None] * 3.0
    spark = rng.random((SIZE, SIZE))
    arr[spark > 0.995] += 18
    arr[spark < 0.004] -= 16

    # 3) 板缝：深灰砂浆缝 + 缝侧 1px 倒角高光 + 缝边轻微压暗
    for g in range(grid):
        p = g * cell
        arr[:, p:p + seam] = seam_col
        arr[:, (p - 1) % SIZE] = hi
        arr[p:p + seam, :] = seam_col
        arr[(p - 1) % SIZE, :] = hi
        for d, k in ((seam, 0.90), (seam + 1, 0.95)):
            arr[:, (p + d) % SIZE] *= k
            arr[(p + d) % SIZE, :] *= k

    arr = np.clip(arr, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB").filter(ImageFilter.GaussianBlur(0.45))


def write_vtf(path: Path, img: Image.Image) -> None:
    """未压缩 BGR888 + mip 链；通道顺序按 BGR 落盘（与 R566 地面管线一致）"""
    w, h = img.size
    vtf = VTF(w, h, version=(7, 4), flags=VTFFlags(0), fmt=ImageFormats.BGR888, bump_scale=1.0)
    bgr = np.asarray(img.convert("RGB"), np.uint8)[:, :, ::-1].copy()
    vtf.get().copy_from(bgr.tobytes(), ImageFormats.BGR888)
    vtf.compute_mipmaps()
    with open(path, "wb") as f:
        vtf.save(f)


VMT_TMPL = '''"LightmappedGeneric"
{
	"$basetexture" "coord2map/%s"
	"$surfaceprop" "concrete"
	"%%keywords" "l4d2,city,ground"
}
'''


def main() -> None:
    REPO_MAT.mkdir(parents=True, exist_ok=True)
    GAME_MAT.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    thumbs = []
    for name, cfg in VARIANTS.items():
        img = build_image(*cfg)
        vtf_p = REPO_MAT / f"{name}.vtf"
        vmt_p = REPO_MAT / f"{name}.vmt"
        write_vtf(vtf_p, img)
        vmt_p.write_text(VMT_TMPL % name, encoding="utf-8")
        for p in (vtf_p, vmt_p):
            shutil.copy2(p, GAME_MAT / p.name)
        img.save(PREVIEW_DIR / f"{name}_src.png")
        thumbs.append(img.resize((400, 400)))
        print("OK", vtf_p, vtf_p.stat().st_size)
    sheet = Image.new("RGB", (800, 400))
    for i, t in enumerate(thumbs):
        sheet.paste(t, (i * 400, 0))
    sheet.save(PREVIEW_DIR / "plaza_pair.jpg", quality=90)


if __name__ == "__main__":
    main()