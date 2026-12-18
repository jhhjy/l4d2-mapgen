# -*- coding: utf-8 -*-
"""
官方材质取样器：从 pak01 VPK 里挑出地面相关贴图，导出 PNG 供"先模仿"用
说明：只读取本机已安装的官方游戏资源（不作为分发内容），用于给自己的材质提供真实纹理基底与配色参照。
用法：
  python tool/vpk_grab.py --list asphalt          # 只列名字
  python tool/vpk_grab.py --grab concrete/blacktop_ext_02
"""
import argparse
import os
import re
import sys

from srctools.vpk import VPK
from srctools.vtf import VTF

VPK_PATH = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"
OUT = r"D:\L4D2_Work\_r566_ground\official"


def candidates(keyword):
    """在 VPK 里按关键词找材质贴图（只找 vtf，跳过 _n/_hdr 等衍生图）"""
    vpk = VPK(VPK_PATH)
    hits = []
    for info in vpk:
        # VPK 迭代给的是 FileInfo，真正的路径在 .path 上
        path = re.search(r'"([^"]+)"', str(info)).group(1)  # FileInfo 的 repr 里带真实路径
        low = path.lower()
        if not low.endswith(".vtf"):
            continue
        if keyword.lower() not in low:
            continue
        if low.endswith(("_n.vtf", "_ssbump.vtf", "_hdr.vtf", "_lr.vtf")):
            continue
        hits.append(path)
    return sorted(hits)


def grab(path, out_dir=OUT):
    """导出单张 VTF 为 PNG（最大 mip）"""
    vpk = VPK(VPK_PATH)
    # FileInfo 才有 read()；按路径匹配拿到文件对象再取字节
    target = None
    for info in vpk:
        if re.search(r'"([^"]+)"', str(info)).group(1) == path:
            target = info
            break
    if target is None:
        raise SystemExit(f"VPK 里没有 {path}")
    data = target.read()
    import io
    img = VTF.read(io.BytesIO(data)).get().to_PIL().convert("RGB")
    os.makedirs(out_dir, exist_ok=True)
    name = re.sub(r"[^0-9a-zA-Z]+", "_", path.replace(".vtf", ""))
    dst = os.path.join(out_dir, name + ".png")
    img.save(dst)
    print(f"{path} -> {dst}  {img.size}")
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", default="")
    ap.add_argument("--grab", default="")
    args = ap.parse_args()
    if args.list:
        for p in candidates(args.list):
            print(p)
    if args.grab:
        grab(args.grab)


if __name__ == "__main__":
    main()



