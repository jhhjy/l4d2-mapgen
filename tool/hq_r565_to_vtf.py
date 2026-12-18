# -*- coding: utf-8 -*-
# R565-HQ 材质 PNG → VTF/VMT 转换器
# 主代理已在 make_r565_materials_hq.py 生成并目检 6 组 HQ albedo + 法线（previews_hq/）；
# 本工具只做入库：PNG → VTF（DXT1 albedo / DXT5 法线，mip 链、sRGB），并按 R565 口径写 VMT。
# 产物同时镜像到游戏目录 left4dead2/materials/coord2map/。
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image
from srctools.vtf import VTF, VTFFlags, ImageFormats

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
HQ = Path(r"D:\L4D2_Work\_r565_mat\previews_hq")
REPO_MAT = REPO / "materials" / "coord2map"
GAME_MAT = GAME / "materials" / "coord2map"
REPORTS = REPO / "reports"

# 六组 HQ 材质的 VMT 口径
# matte: 砖/混凝土哑光弱高光；metal: 金属屋面/底商带 envmap；glass: 玻璃保留菲涅尔反射
SPEC = {
    "brick": {
        "surfaceprop": "brick", "kind": "matte",
        "phong": (8, 0.08, (0.62, 0.62, 0.62)),
    },
    "facade_concrete": {
        "surfaceprop": "concrete", "kind": "matte",
        "phong": (10, 0.08, (0.60, 0.60, 0.60)),
    },
    "roof": {
        "surfaceprop": "metal", "kind": "metal",
        "phong": (18, 0.15, (0.50, 0.52, 0.54)),
    },
    "shopfront": {
        "surfaceprop": "metal", "kind": "metal",
        "phong": (18, 0.15, (0.46, 0.48, 0.50)),
    },
    "window_glass": {
        "surfaceprop": "glass", "kind": "glass",
        "phong": (160, 0.28, (0.40, 0.48, 0.58)),
    },
    "curtain_glass": {
        "surfaceprop": "glass", "kind": "curtain",
        "phong": (120, 0.25, (0.42, 0.50, 0.58)),
    },
}


def write_vtf(path: Path, img: Image.Image, normal: bool) -> None:
    """srctools 落 VTF 7.4；法线 DXT5+NORMAL，albedo DXT1；compute_mipmaps 生成 mip 链。"""
    w, h = img.size
    if normal:
        vtf = VTF(w, h, version=(7, 4), flags=VTFFlags.NORMAL | VTFFlags.HINT_DXT5,
                  fmt=ImageFormats.DXT5, bump_scale=1.0)
    else:
        vtf = VTF(w, h, version=(7, 4), fmt=ImageFormats.DXT1)
    frame = vtf.get()
    frame.copy_from(img.convert("RGBA").tobytes(), ImageFormats.RGBA8888)
    vtf.compute_mipmaps()
    with path.open("wb") as f:
        vtf.save(f)


def build_vmt(name: str, spec: dict) -> str:
    """按 R565 口径生成 VMT；法线切线空间 DirectX 风格，$ssbump 1。"""
    exp, boost, tint = spec["phong"]
    lines = [f'"LightmappedGeneric"', "{",
             f'\t"$basetexture" "coord2map/{name}"',
             f'\t"$bumpmap" "coord2map/{name}_n"',
             f'\t"$surfaceprop" "{spec["surfaceprop"]}"',
             '\t"$ssbump" "1"']
    if spec["kind"] in ("matte", "metal", "glass", "curtain"):
        lines += [
            '\t"$phong" "1"',
            f'\t"$phongexponent" "{exp:g}"',
            f'\t"$phongboost" "{boost:g}"',
            f'\t"$phongtint" "[{tint[0]:g} {tint[1]:g} {tint[2]:g}]"',
            '\t"$phongfresnelranges" "[0.05 0.2 0.5]"',
        ]
    if spec["kind"] == "metal":
        lines += ['\t"$envmap" "env_cubemap"']
    if spec["kind"] == "curtain":
        # 幕墙：半透双面；反射压成弱对比，避免整片镜面发黑
        lines += [
            '\t"$translucent" "1"',
            '\t"$nocull" "1"',
            '\t"$envmapcontrast" "0.4"',
        ]
    lines += ['\t"%keywords" "l4d2,city,facade"', "}", ""]
    return "\n".join(lines)


def appearance(img: Image.Image) -> dict:
    """PIL 灰度直方图累积分位，口径与 r565_appearance_stats.py 一致。"""
    g = np.asarray(img.convert("L"), dtype=np.float32).reshape(-1)
    p5, p50, p95 = np.percentile(g, [5, 50, 95])
    return {"mean": round(float(g.mean()), 1), "p5": round(float(p5), 1),
            "p50": round(float(p50), 1), "p95": round(float(p95), 1),
            "span": round(float(p95 - p5), 1)}


def main() -> None:
    REPO_MAT.mkdir(parents=True, exist_ok=True)
    GAME_MAT.mkdir(parents=True, exist_ok=True)
    report = {}
    for name, spec in SPEC.items():
        alb_png = HQ / f"{name}.png"
        nrm_png = HQ / f"{name}_n.png"
        alb = Image.open(alb_png).convert("RGB")
        nrm = Image.open(nrm_png).convert("RGB")
        write_vtf(REPO_MAT / f"{name}.vtf", alb, normal=False)
        write_vtf(REPO_MAT / f"{name}_n.vtf", nrm, normal=True)
        (REPO_MAT / f"{name}.vmt").write_text(build_vmt(name, spec), encoding="ascii")
        # 镜像到游戏目录
        for ext in ("vtf", "vmt"):
            shutil.copy2(REPO_MAT / f"{name}.{ext}", GAME_MAT / f"{name}.{ext}")
        shutil.copy2(REPO_MAT / f"{name}_n.vtf", GAME_MAT / f"{name}_n.vtf")
        report[name] = appearance(alb)
        print(f"{name:20s} ok  {report[name]}", flush=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "r565_hq_appearance.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("appearance ->", REPORTS / "r565_hq_appearance.json", flush=True)


if __name__ == "__main__":
    main()
