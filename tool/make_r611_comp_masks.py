# -*- coding: utf-8 -*-
# R611 城市写字楼幕墙派生材质蒙版生成器
# ---------------------------------------------------------------------------
# 背景：
#   官方 buildings/composite003/005/007.vmt 自带 "$basealphaenvmapmask 1"，
#   而官方 VTF 的 alpha 通道白位落在混凝土层间带/窗框上、黑位才是窗玻璃，
#   导致 R610 烘焙 env_cubemap 后混凝土带大面积映出 128px HDR 噪点（砂砾闪点）。
#   官方同名 VMT 不能用 loose 覆盖（R605 已验证模型材质失效），因此 R611 改为
#   派生材质 coord2map/city_comp3/5/7：保留官方基贴图，用本脚本生成的
#   「窗格=白、墙面=黑」反相 alpha 蒙版作为 $envmapmask，只让窗玻璃反射城市。
#
# 产物（默认写仓库 materials/coord2map，亦可用 --game 同步到游戏 loose）：
#   materials/coord2map/city_comp3_mask.vtf  ← 来自 buildings/composite003.vtf
#   materials/coord2map/city_comp5_mask.vtf  ← 来自 buildings/composite005.vtf
#   materials/coord2map/city_comp7_mask.vtf  ← 来自 buildings/composite007.vtf
#
# 用法：
#   python tool/make_r611_comp_masks.py
#   python tool/make_r611_comp_masks.py --game "D:/SteamLibrary/steamapps/common/Left 4 Dead 2"
# ---------------------------------------------------------------------------
import argparse
import io
import os
import sys

from PIL import Image, ImageFilter, ImageOps
from srctools import vtf
from srctools.vpk import VPK

# 三张官方幕墙：派生名 → 官方 VMT/VTF 基名
TARGETS = [
    ("city_comp3_mask", "buildings/composite003"),
    ("city_comp5_mask", "buildings/composite005"),
    ("city_comp7_mask", "buildings/composite007"),
]


def load_from_pak(game_dir: str, vpk_name: str, inner_path: str) -> bytes:
    """从游戏 pak01_dir.vpk 读取官方素材（找不到时抛清晰错误，不静默）。"""
    dir_vpk = os.path.join(game_dir, "left4dead2", vpk_name)
    if not os.path.exists(dir_vpk):
        raise FileNotFoundError(f"找不到官方 VPK：{dir_vpk}")
    pak = VPK(dir_vpk)
    return pak[inner_path].read()


def make_mask_from_alpha(png_alpha: Image.Image) -> Image.Image:
    """把官方 alpha（白=墙面、黑=窗格）反相为 envmapmask（白=窗格、黑=墙面），并轻模糊去锯齿。"""
    inv = ImageOps.invert(png_alpha.convert("L"))          # 白=窗格
    inv = inv.filter(ImageFilter.GaussianBlur(radius=0.6))  # 轻模糊：保住窗框硬边又防采样闪烁
    return inv.convert("RGB")


def save_vtf(path: str, img: Image.Image) -> None:
    """把 PIL 图像存成未压缩 BGR888 VTF（512² 约 0.8MB，足够蒙版用，无 libsquish 依赖）。"""
    w, h = img.size
    if w & (w - 1) or h & (h - 1):
        raise ValueError(f"VTF 尺寸必须为 2 的幂：{w}x{h}")
    # 【R611 踩坑】srctools 默认写 VTF 7.5，L4D2（Source 2007 分支）只认 7.4 及以下；
    #   7.5 进图会报 "Encountered VTF file with an invalid minor version! / Error reading texture header"。
    v = vtf.VTF(w, h, version=(7, 4), fmt=vtf.ImageFormats.BGR888)
    v.get().copy_from(img.convert("RGB").tobytes(), vtf.ImageFormats.BGR888)
    with open(path, "wb") as f:
        v.save(f)


def main() -> int:
    ap = argparse.ArgumentParser(description="生成 R611 城市写字楼幕墙窗格反射蒙版 VTF")
    ap.add_argument("--game", default=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2",
                    help="L4D2 游戏根目录（用于读取 pak01_dir.vpk 与同步 loose）")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                  "materials", "coord2map"),
                    help="VTF 输出目录（默认仓库 materials/coord2map）")
    ap.add_argument("--only-repo", action="store_true", help="只写 --out，不复制到游戏 loose")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    game_mats = os.path.join(args.game, "left4dead2", "materials", "coord2map")
    copied_game = 0
    for out_name, base in TARGETS:
        # 官方 VMT 基名 → VTF 路径（buildings/composite003 → materials/buildings/composite003.vtf）
        vtf_inner = "materials/" + base + ".vtf"
        raw = load_from_pak(args.game, "pak01_dir.vpk", vtf_inner)
        official = vtf.VTF.read(io.BytesIO(raw))
        rgba = official.get().to_PIL()
        alpha = rgba.split()[-1]
        hist = alpha.histogram()
        total = sum(hist)
        white_frac = sum(hist[129:]) / total                # 官方 alpha 白位占比（墙面）
        mask = make_mask_from_alpha(alpha)
        out_path = os.path.join(args.out, out_name + ".vtf")
        save_vtf(out_path, mask)
        # 自检回读：确认文件头、尺寸、窗格/墙面均值符合预期（墙面黑≈0，窗格白≈255）
        with open(out_path, "rb") as rf:
            back = vtf.VTF.read(rf).get().to_PIL().convert("L")
        px = back.load()
        w, h = back.size
        print(f"{out_name}.vtf  {w}x{h}  {os.path.getsize(out_path)} B  "
              f"官方alpha白位={white_frac*100:4.1f}%  反相后均值={sum(back.histogram()[i]*i for i in range(256))/total/255:.3f}  "
              f"左上={px[0,0]} 中心={px[w//2,h//2]}")
        if not args.only_repo:
            os.makedirs(game_mats, exist_ok=True)
            dst = os.path.join(game_mats, out_name + ".vtf")
            with open(out_path, "rb") as sf, open(dst, "wb") as df:
                df.write(sf.read())
            copied_game += 1
    print(f"✅ 生成 {len(TARGETS)} 张蒙版 VTF → {args.out}" + (f"（并同步游戏 loose ×{copied_game}）" if copied_game else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())