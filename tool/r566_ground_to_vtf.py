# -*- coding: utf-8 -*-
"""
R566 地面材质入库：PNG → VTF（未压缩 BGR888）+ VMT，并镜像到游戏目录
口径与 R565 修正后一致：法线/底色都用未压缩 BGR888（避免 DXT 块痕与 DXT5nm 误读），
VMT 不写 $ssbump。地面材质整体偏哑光，只有灌缝沥青与路缘石给极弱的 phong。
"""
import shutil
from pathlib import Path

import numpy as np
from PIL import Image
from srctools.vtf import VTF, VTFFlags, ImageFormats

SRC = Path(r"D:\L4D2_Work\_r566_ground")
REPO_MAT = Path(r"D:\L4D2_Work\repo\materials\coord2map")
GAME_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map")

# 名称 -> (surfaceprop, phong 三件套或 None)
SPEC = {
    "ground_asphalt_a": ("asphalt", (9, 0.05, (0.5, 0.5, 0.52))),
    "ground_asphalt_b": ("asphalt", (9, 0.05, (0.5, 0.5, 0.52))),
    "ground_sidewalk_a": ("concrete", None),
    "ground_sidewalk_b": ("concrete", None),
    "ground_crosswalk": ("concrete", (7, 0.04, (0.55, 0.55, 0.55))),
    "ground_curb": ("concrete", (8, 0.06, (0.52, 0.52, 0.52))),
    "ground_soil": ("dirt", None),
    # 【R567】地面池扩到每类 3 变体
    "ground_asphalt_c": ("asphalt", (9, 0.05, (0.5, 0.5, 0.52))),
    "ground_sidewalk_c": ("concrete", None),
}
# 源文件名 -> 目标材质名（soil 复用 ground_dirt 的图）
SRC_NAME = {"ground_asphalt_a": "asphalt_a", "ground_asphalt_b": "asphalt_b",
            "ground_sidewalk_a": "sidewalk_a", "ground_sidewalk_b": "sidewalk_b",
            "ground_crosswalk": "crosswalk", "ground_curb": "curb", "ground_soil": "ground_dirt",
            "ground_asphalt_c": "asphalt_c", "ground_sidewalk_c": "sidewalk_c"}


def write_vtf(path: Path, img: Image.Image, normal: bool) -> None:
    """未压缩 BGR888 + NORMAL 标志（法线）+ mip 链；通道序按 BGR 落盘"""
    w, h = img.size
    flags = VTFFlags.NORMAL if normal else VTFFlags(0)
    vtf = VTF(w, h, version=(7, 4), flags=flags, fmt=ImageFormats.BGR888, bump_scale=1.0)
    bgr = np.asarray(img.convert("RGB"), np.uint8)[:, :, ::-1].copy()
    vtf.get().copy_from(bgr.tobytes(), ImageFormats.BGR888)
    vtf.compute_mipmaps()
    with path.open("wb") as f:
        vtf.save(f)


def build_vmt(name: str, prop: str, phong) -> str:
    """地面 VMT：默认全哑光，只有需要的地方给极弱高光"""
    lines = ['"LightmappedGeneric"', "{",
             f'\t"$basetexture" "coord2map/{name}"',
             f'\t"$bumpmap" "coord2map/{name}_n"',
             f'\t"$surfaceprop" "{prop}"']
    if phong:
        exp, boost, tint = phong
        lines += ['\t"$phong" "1"', f'\t"$phongexponent" "{exp:g}"',
                  f'\t"$phongboost" "{boost:g}"',
                  f'\t"$phongtint" "[{tint[0]:g} {tint[1]:g} {tint[2]:g}]"',
                  '\t"$phongfresnelranges" "[0.06 0.25 0.6]"']
    lines += ['\t"%keywords" "l4d2,city,ground"', "}", ""]
    return "\n".join(lines)


def main() -> None:
    REPO_MAT.mkdir(parents=True, exist_ok=True)
    GAME_MAT.mkdir(parents=True, exist_ok=True)
    for name, (prop, phong) in SPEC.items():
        src = SRC_NAME[name]
        alb = Image.open(SRC / f"{src}.png").convert("RGB")
        nrm = Image.open(SRC / f"{src}_n.png").convert("RGB")
        write_vtf(REPO_MAT / f"{name}.vtf", alb, normal=False)
        write_vtf(REPO_MAT / f"{name}_n.vtf", nrm, normal=True)
        (REPO_MAT / f"{name}.vmt").write_text(build_vmt(name, prop, phong), encoding="ascii")
        for f in (f"{name}.vtf", f"{name}_n.vtf", f"{name}.vmt"):
            shutil.copy2(REPO_MAT / f, GAME_MAT / f)
        print(f"{name:18s} <- {src:12s} {alb.size} ok", flush=True)
    print("入库完成：", len(SPEC), "组")


if __name__ == "__main__":
    main()
