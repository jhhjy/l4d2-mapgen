# -*- coding: utf-8 -*-
"""
R605 空调外机材质升级：把官方 air_conditioner001 从泛黄旧米色重绘为冷灰金属机壳
=====================================================================
背景：
  city 三图立面上的 `models/props_urban/air_conditioner001.mdl` 使用官方贴图
  `models/props_urban/airconditioner001.vtf` 与同名 VMT。原贴图是 512×512 图集，
  外壳偏暖米黄、带大片污渍，夜景下像纸箱。R604 实拍 s1/s3 里仍很显眼，Q5 待办
  明确要求“棕色空调外机原模型/材质升级”。

关键事实（R605 预检第一版失败教训）：
  直接在 loose `materials/models/props_urban/airconditioner001.vmt` 覆盖同名官方 VMT
  在 L4D2 中不生效（引擎仍取 pak01 VPK 里的旧材质，实拍外机仍是棕盒）。改为派生模型：
    - 从本机官方 VPK 复制 `air_conditioner001.{mdl,vvd,dx90.vtx,phy}` 到
      `models/coord2map/ac_outdoor_clean001.*`（完全不改几何/碰撞/包围盒）；
    - 只在 MDL 二进制里把材质名 `models/props_urban/airconditioner001`（恰好 36 字节）
      等长替换成 `models/coord2map/ac_outdoor_clean001`（同为 36 字节，不移动任何偏移）；
    - 新材质 VMT `materials/models/coord2map/ac_outdoor_clean001.vmt` 指向新贴图，
      不再与 VPK 同名，必然命中。

贴图做法：
  1. 本脚本只读取本机已装游戏的官方 VTF，按亮度把它重映射为“冷灰喷漆金属”色阶：
     保留原有 UV 图集布局、黑色掏空区（风扇口/未见区）、百叶阴影与划痕层次；
     把外壳主峰亮度段映射到约 RGB(124,132,141) 的冷灰色，深色百叶压到冷蓝灰，
     黑色区域保持纯黑；叠加极轻的竖向拉丝噪声，避免塑料感。
  2. 生成 `coord2map/ac_outdoor_clean.vtf`（BGR888 VTF7.4 带 mip），VTF 不入库，
     由本脚本在本地重建并同步仓库 materials 与游戏 loose。

产物落盘（全部在本地生成，不把官方二进制提交进仓库）：
  - 仓库 tracked：`materials/models/coord2map/ac_outdoor_clean001.vmt`（文本）
  - 仓库 ignored：`materials/coord2map/ac_outdoor_clean.vtf`
  - 仓库 ignored：`tool/generated/models/coord2map/ac_outdoor_clean001.{mdl,vvd,dx90.vtx,phy}`
    （打包时由 coord2map.mjs 复制进 <map>.assets / VPK）
  - 游戏 loose：`left4dead2/models/coord2map/` 四件套、
    `left4dead2/materials/models/coord2map/ac_outdoor_clean001.vmt`、
    `left4dead2/materials/coord2map/ac_outdoor_clean.vtf`
  - 诊断目录：新旧贴图对照 `ac_before_after.jpg`

用法：
  python tool/make_r605_ac_material.py --no-deploy   # 只出预览与待部署文件到诊断目录
  python tool/make_r605_ac_material.py               # 生成并部署到仓库 + 游戏 loose
"""
import argparse
import hashlib
import io
import os
import re

import numpy as np
from PIL import Image
from srctools.vpk import VPK
from srctools.vtf import VTF, ImageFormats, VTFFlags

VPK_PATH = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"
SRC_VTF = "materials/models/props_urban/airconditioner001.vtf"
DIAG_DIR = r"D:\L4D2_Work\_r605_ac_diag"
REPO_ROOT = r"D:\L4D2_Work\repo"
GAME_DIR = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2"
TEX_NAME = "ac_outdoor_clean"
MODEL_NAME = "ac_outdoor_clean001"       # 与官方 air_conditioner001 等长，便于打包辨认
OLD_MAT = b"models/props_urban/airconditioner001"
NEW_MAT = b"models/coord2map/ac_outdoor_clean001"
assert len(OLD_MAT) == len(NEW_MAT) == 36, "材质名必须与官方 MDL 内字符串严格等长"
# 官方模型四件套（VPK 内路径 → 新 basename）
MODEL_PARTS = [
    ("models/props_urban/air_conditioner001.mdl", MODEL_NAME + ".mdl"),
    ("models/props_urban/air_conditioner001.vvd", MODEL_NAME + ".vvd"),
    ("models/props_urban/air_conditioner001.dx90.vtx", MODEL_NAME + ".dx90.vtx"),
    ("models/props_urban/air_conditioner001.phy", MODEL_NAME + ".phy"),
]

# 新材质 VMT：路径不再与官方 VPK 冲突，必然被引擎加载
VMT_TEXT = '''"VertexLitGeneric"
{
\t"$basetexture" "coord2map/ac_outdoor_clean"
\t"$model" "1"
\t"$surfaceprop" "metal"
\t"$phong" "1"
\t"$phongexponent" "26"
\t"$phongboost" "0.10"
\t"$phongtint" "[0.68 0.76 0.88]"
\t"$phongfresnelranges" "[0.05 0.22 0.55]"
\t"%keywords" "l4d2,city,prop"
}
'''


def read_vpk_map():
    """遍历官方 VPK，返回关键路径 → 原始字节字典（只取本脚本用到的少量文件）。"""
    wanted = {SRC_VTF.lower()} | {p.lower() for p, _ in MODEL_PARTS}
    found = {}
    vpk = VPK(VPK_PATH)
    for info in vpk:
        m = re.search(r'"([^"]+)"', str(info))
        if not m:
            continue
        p = m.group(1)
        if p.lower() in wanted:
            found[p.lower()] = info.read()
            if len(found) == len(wanted):
                break
    missing = wanted - set(found)
    if missing:
        raise SystemExit("VPK 内缺少：" + ", ".join(sorted(missing)))
    return found


def read_official_vtf(found):
    """把官方原空调贴图解析为 PIL RGB 图。"""
    raw = found[SRC_VTF.lower()]
    vtf = VTF.read(io.BytesIO(raw))
    return vtf.get().to_PIL().convert("RGB")


def recolor_clean_metal(src_img):
    """把泛黄外壳重绘为冷灰喷漆金属，保留 UV 图集全部明暗层次与黑色掏空区。"""
    a = np.asarray(src_img, np.float32)
    lum = 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]

    # 映射曲线：纯黑保持 0；深色金属件(60~110)压到冷暗灰；外壳(120~180)抬亮到干净冷灰
    # 线性增益 1.12 后再夹取，既保留百叶暗纹，又让机壳在夜景灯下不发脏黄。
    new_l = np.clip(lum * 1.12, 0.0, 220.0)
    tint = np.array([0.925, 0.990, 1.055], np.float32)  # 冷灰色偏：R 略低、B 略高
    out = new_l[:, :, None] * tint[None, None, :]

    # 极轻竖向拉丝：沿 v 方向拉长的细纹，只在非黑区域叠加，幅度 ±2.2
    rng = np.random.default_rng(60501)
    streak = rng.normal(0.0, 1.0, size=(1, src_img.width)).astype(np.float32)
    streak = (streak + np.roll(streak, 1, axis=1) + np.roll(streak, -1, axis=1)) / 3.0
    mask_nonblack = (lum > 8.0).astype(np.float32)[:, :, None]
    out += (streak[:, :, None] * 2.2) * mask_nonblack

    # 暗区（原图 < 30）保持偏冷近黑，避免把风扇口染灰；黑区严格归零
    out = np.where(lum[:, :, None] > 8.0, out, 0.0)
    # 轻微压暗 8~70 的原图区域（工具管线/阴影），提高外壳与暗部对比
    lowmask = ((lum >= 8.0) & (lum < 70.0)).astype(np.float32)[:, :, None]
    out = out * (1.0 - 0.08 * lowmask)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def write_vtf_bgr(path, img):
    """写未压缩 BGR888 VTF 7.4 带完整 mip 链（与 R603 地铁材质脚本同口径）。"""
    w, h = img.size
    vtf = VTF(w, h, version=(7, 4), flags=VTFFlags(0), fmt=ImageFormats.BGR888, bump_scale=1.0)
    frame = vtf.get()
    arr = np.asarray(img.convert("RGB"), np.uint8)[:, :, ::-1].copy()
    frame.copy_from(arr.tobytes(), ImageFormats.BGR888)
    vtf.compute_mipmaps()
    with open(path, "wb") as f:
        vtf.save(f)


def md5_bytes(data):
    """计算字节流 MD5（大写），供验收记录引用。"""
    return hashlib.md5(data).hexdigest().upper()


def build_derived_models(found):
    """复制官方四件套并等长替换 MDL 内材质名，返回 {basename: bytes}。"""
    out = {}
    for src, dst_name in MODEL_PARTS:
        data = found[src.lower()]
        if dst_name.endswith(".mdl"):
            n = data.count(OLD_MAT)
            if n != 1:
                raise SystemExit(f"MDL 内材质名出现 {n} 次（预期 1 次），拒绝盲改")
            data = data.replace(OLD_MAT, NEW_MAT)
            # 仅等长替换，文件长度必须完全不变
        out[dst_name] = data
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-deploy", action="store_true", help="只写入诊断目录，不改仓库与游戏目录")
    args = ap.parse_args()

    os.makedirs(DIAG_DIR, exist_ok=True)
    found = read_vpk_map()
    src_img = read_official_vtf(found)
    src_img.save(os.path.join(DIAG_DIR, "ac_orig.png"))
    new_img = recolor_clean_metal(src_img)

    # 新旧对照拼板：左原图、右新图，便于离线目检色偏/亮度是否过曝
    sheet = Image.new("RGB", (1024, 512), (20, 20, 20))
    sheet.paste(src_img, (0, 0))
    sheet.paste(new_img, (512, 0))
    sheet_path = os.path.join(DIAG_DIR, "ac_before_after.jpg")
    sheet.save(sheet_path, quality=93)

    # 统计亮度，数字结论可追溯
    src_l = np.asarray(src_img, np.float32).mean(axis=2)
    new_l = np.asarray(new_img, np.float32).mean(axis=2)
    print(f"原图亮区(>30)均值 RGB={np.asarray(src_img, np.float32)[src_l > 30].mean(0).round(1)} "
          f"亮度={src_l[src_l > 30].mean():.1f}")
    print(f"新图亮区(>30)均值 RGB={np.asarray(new_img, np.float32)[src_l > 30].mean(0).round(1)} "
          f"亮度={new_l[src_l > 30].mean():.1f}")
    print(f"对照图：{sheet_path}")

    # 诊断目录先产出完整待部署文件（贴图 + VMT + 派生模型四件套）
    diag_vtf = os.path.join(DIAG_DIR, TEX_NAME + ".vtf")
    diag_vmt = os.path.join(DIAG_DIR, MODEL_NAME + ".vmt")
    write_vtf_bgr(diag_vtf, new_img)
    with open(diag_vmt, "w", encoding="ascii", newline="\n") as f:
        f.write(VMT_TEXT)
    derived = build_derived_models(found)
    model_diag = os.path.join(DIAG_DIR, "model_r605")
    os.makedirs(model_diag, exist_ok=True)
    for fn, data in derived.items():
        with open(os.path.join(model_diag, fn), "wb") as f:
            f.write(data)
    print(f"VTF MD5={hashlib.md5(open(diag_vtf,'rb').read()).hexdigest().upper()} 大小={os.path.getsize(diag_vtf)}")
    for fn, data in derived.items():
        print(f"派生模型 {fn} {len(data)} B MD5={md5_bytes(data)}")

    if args.no_deploy:
        print("no-deploy：仅诊断目录，不写仓库/游戏目录")
        return

    # ---------- 仓库落盘 ----------
    # 1) tracked 文本 VMT
    repo_vmt = os.path.join(REPO_ROOT, "materials", "models", "coord2map", MODEL_NAME + ".vmt")
    os.makedirs(os.path.dirname(repo_vmt), exist_ok=True)
    with open(repo_vmt, "w", encoding="ascii", newline="\n") as f:
        f.write(VMT_TEXT)
    # 2) ignored VTF（本地打包/构建材料真源）
    repo_vtf = os.path.join(REPO_ROOT, "materials", "coord2map", TEX_NAME + ".vtf")
    os.makedirs(os.path.dirname(repo_vtf), exist_ok=True)
    with open(diag_vtf, "rb") as fi, open(repo_vtf, "wb") as fo:
        fo.write(fi.read())
    # 3) ignored 派生模型四件套（供 coord2map --package 复制进资产目录/VPK）
    repo_models = os.path.join(REPO_ROOT, "tool", "generated", "models", "coord2map")
    os.makedirs(repo_models, exist_ok=True)
    for fn, data in derived.items():
        with open(os.path.join(repo_models, fn), "wb") as f:
            f.write(data)

    # ---------- 游戏 loose 落盘 ----------
    game_models = os.path.join(GAME_DIR, "models", "coord2map")
    os.makedirs(game_models, exist_ok=True)
    for fn, data in derived.items():
        with open(os.path.join(game_models, fn), "wb") as f:
            f.write(data)
    game_vmt = os.path.join(GAME_DIR, "materials", "models", "coord2map", MODEL_NAME + ".vmt")
    game_vtf = os.path.join(GAME_DIR, "materials", "coord2map", TEX_NAME + ".vtf")
    os.makedirs(os.path.dirname(game_vmt), exist_ok=True)
    os.makedirs(os.path.dirname(game_vtf), exist_ok=True)
    with open(diag_vmt, "rb") as fi, open(game_vmt, "wb") as fo:
        fo.write(fi.read())
    with open(diag_vtf, "rb") as fi, open(game_vtf, "wb") as fo:
        fo.write(fi.read())
    print(f"已部署仓库：{repo_vmt} / VTF / 派生模型四件套")
    print(f"已部署游戏：{game_models} / {game_vmt} / {game_vtf}")


if __name__ == "__main__":
    main()