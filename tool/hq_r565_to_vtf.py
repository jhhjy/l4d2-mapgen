# -*- coding: utf-8 -*-
# R565-HQ 材质 PNG → VTF/VMT 转换器
# 主代理已在 make_r565_materials_hq.py 生成并目检 6 组 HQ albedo + 法线（previews_hq/）；
# 本工具只做入库：PNG → VTF（未压缩 BGR888，mip 链），并按 R565 口径写 VMT。
#
# 【2026-12-18 主代理裁定·法线编码纠错】
# 旧版把法线按 DXT5 存，但内容是「普通切线空间法线放在 RGB、alpha 恒 255」。
# 起源引擎对带 HINT_DXT5 的 $bumpmap 一律按 DXT5nm 解释（X 读 alpha、Y 读 green），
# 于是法线 X 被当成常数 1.0 —— 实测证据：vtf_normal_probe.py 对 facade_concrete_n.vtf
# 报 A: mean=255 std=0.0、R: std=9.0、B: mean=254.2，即 X 在 R 而不在 alpha。
# 后果是墙面/玻璃的高光方向整体错位，看起来「平、塑料」。
# 现在改为未压缩 BGR888：引擎直接按 RGB 读法线，且没有 DXT 的 4×4 块痕（大平面最显脏）。
# 同时 VMT 去掉 "$ssbump 1"：SSBump 是 Valve 预计算辐照格式，与普通法线不兼容，混用会进一步失真。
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
    # 【R567 第二批·室内】主代理 12-18 夜生成（make_r567_interior.py，--src D:\L4D2_Work\_r567_interior）
    # wall_interior：乳胶漆墙面（哑光弱高光）；floor_terrazzo：磨光水磨石（较紧的高光）；
    # ceiling_tile：矿棉吸音板吊顶（几乎全哑）；metal_panel：竖向拉丝钢（带 envmap）。
    "wall_interior": {
        "surfaceprop": "plaster", "kind": "matte",
        "phong": (6, 0.04, (0.62, 0.62, 0.62)),
    },
    "floor_terrazzo": {
        "surfaceprop": "tile", "kind": "matte",
        "phong": (42, 0.24, (0.70, 0.70, 0.70)),
    },
    "ceiling_tile": {
        "surfaceprop": "plaster", "kind": "matte",
        "phong": (5, 0.03, (0.66, 0.66, 0.66)),
    },
    "metal_panel": {
        "surfaceprop": "metal", "kind": "metal",
        "phong": (24, 0.18, (0.55, 0.57, 0.60)),
    },
    # 【R567 第三批·门窗】主代理 12-18 深夜生成（make_r567_doors.py，--src D:\L4D2_Work\_r567_doors）
    # door_steel：喷塑钢质防火门板（哑光弱高光）；frame_alu：深灰喷粉铝合金框（金属带 envmap）；
    # door_wood：胡桃木饰面门板（缎面清漆，中等高光 + 微暖反光）。
    "door_steel": {
        "surfaceprop": "metal", "kind": "matte",
        "phong": (10, 0.07, (0.62, 0.62, 0.62)),
    },
    "frame_alu": {
        "surfaceprop": "metal", "kind": "metal",
        "phong": (30, 0.22, (0.50, 0.52, 0.55)),
    },
    "door_wood": {
        "surfaceprop": "wood", "kind": "matte",
        "phong": (30, 0.14, (0.55, 0.48, 0.40)),
    },
}


def write_vtf(path: Path, img: Image.Image, normal: bool) -> None:
    """srctools 落 VTF 7.4；albedo 与法线都用未压缩 BGR888 + 完整 mip 链。

    法线用未压缩的原因见文件头：DXT5 会被引擎按 DXT5nm 解释，且 4×4 块痕在大平面上很明显。
    """
    w, h = img.size
    flags = VTFFlags.NORMAL if normal else VTFFlags(0)
    vtf = VTF(w, h, version=(7, 4), flags=flags, fmt=ImageFormats.BGR888, bump_scale=1.0)
    frame = vtf.get()
    # BGR888 在文件里是「蓝、绿、红」三字节序，所以把 PIL 的 RGB 反一下再写，
    # 否则引擎读到的蓝色通道会是法线的 X/Z，光照方向整体错位（2026-12-18 实测验证过）。
    bgr = np.asarray(img.convert("RGB"), np.uint8)[:, :, ::-1].copy()
    frame.copy_from(bgr.tobytes(), ImageFormats.BGR888)
    vtf.compute_mipmaps()
    with path.open("wb") as f:
        vtf.save(f)


def build_vmt(name: str, spec: dict) -> str:
    """按 R565 口径生成 VMT；法线为普通切线空间（DirectX G 向下），不写 $ssbump。"""
    exp, boost, tint = spec["phong"]
    lines = [f'"LightmappedGeneric"', "{",
             f'\t"$basetexture" "coord2map/{name}"',
             f'\t"$bumpmap" "coord2map/{name}_n"',
             f'\t"$surfaceprop" "{spec["surfaceprop"]}"']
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
    """默认全量入库并镜像到游戏目录；--only/--out/--no-deploy 供单材质试转用。"""
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="只转某个材质名，如 facade_concrete")
    ap.add_argument("--src", default="", help="改读指定 PNG 源目录（默认 previews_hq，如 R567 的 _r567_facade）")
    ap.add_argument("--out", default="", help="改写到指定目录（不碰仓库/游戏目录）")
    ap.add_argument("--no-deploy", action="store_true", help="只写仓库，不镜像到游戏目录")
    args = ap.parse_args()

    names = [args.only] if args.only else list(SPEC)
    out_dir = Path(args.out) if args.out else REPO_MAT
    out_dir.mkdir(parents=True, exist_ok=True)
    if not args.out:
        GAME_MAT.mkdir(parents=True, exist_ok=True)
    report = {}
    if args.only and (REPORTS / "r565_hq_appearance.json").exists():
        # 单材质重转时不清掉其它材质的外观分位记录（合并而不是覆盖）
        report = json.loads((REPORTS / "r565_hq_appearance.json").read_text(encoding="utf-8"))
    src_dir = Path(args.src) if args.src else HQ
    for name in names:
        spec = SPEC[name]
        alb_png = src_dir / f"{name}.png"
        nrm_png = src_dir / f"{name}_n.png"
        alb = Image.open(alb_png).convert("RGB")
        nrm = Image.open(nrm_png).convert("RGB")
        write_vtf(out_dir / f"{name}.vtf", alb, normal=False)
        write_vtf(out_dir / f"{name}_n.vtf", nrm, normal=True)
        (out_dir / f"{name}.vmt").write_text(build_vmt(name, spec), encoding="ascii")
        # 镜像到游戏目录（--out 或 --no-deploy 时跳过，避免试转污染线上材质）
        if not args.out and not args.no_deploy:
            for ext in ("vtf", "vmt"):
                shutil.copy2(out_dir / f"{name}.{ext}", GAME_MAT / f"{name}.{ext}")
            shutil.copy2(out_dir / f"{name}_n.vtf", GAME_MAT / f"{name}_n.vtf")
        report[name] = appearance(alb)
        print(f"{name:20s} ok  {report[name]}", flush=True)
    if args.out:
        print("试转输出 ->", out_dir, flush=True)
        return
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "r565_hq_appearance.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("appearance ->", REPORTS / "r565_hq_appearance.json", flush=True)


if __name__ == "__main__":
    main()
