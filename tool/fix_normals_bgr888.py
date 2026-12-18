# -*- coding: utf-8 -*-
"""
全量法线贴图重编码（DXT5 + 恒定 alpha → 未压缩 BGR888）
背景（2026-12-18 主代理实测）：coord2map 下几乎所有 *_n.vtf 都是「DXT5 容器 + 普通 RGB 法线 + alpha 恒 255」，
并带 HINT_DXT5 标志。起源引擎见到 HINT_DXT5 就按 DXT5nm 解释——X 从 alpha 读、Y 从 green 读，
alpha 恒 255 等于把 X 钉成 1.0，法线整体歪向侧面，墙面高光方向错位、观感发平。
做法：解出最大 mip 的 RGB，原样当 XYZ，重写成未压缩 BGR888（带 NORMAL 标志、不带 HINT_DXT5），
再算 mip 链；原文件先备份到 D:\\L4D2_Work\\_r565_mat\\bak_normals\\。
用法：
  python tool/fix_normals_bgr888.py --dry-run      # 只体检、不写
  python tool/fix_normals_bgr888.py                # 全量重编码并镜像到游戏目录
  python tool/fix_normals_bgr888.py --only brick_n.vtf
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import numpy as np
from srctools.vtf import VTF, VTFFlags, ImageFormats

REPO_MAT = Path(r"D:\L4D2_Work\repo\materials\coord2map")
GAME_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map")
BAK = Path(r"D:\L4D2_Work\_r565_mat\bak_normals")


def read_largest_rgb(path: Path) -> tuple[np.ndarray, int, int]:
    """读最大 mip，返回 (h,w,3) 的 BGR 字节序数组（与 BGR888 落盘一致）

    srctools 的 Frame 没有 copy_to，但提供 to_PIL（内部已处理 DXT5 解码），直接用它。
    """
    with path.open("rb") as f:
        vtf = VTF.read(f)
        img = vtf.get().to_PIL().convert("RGB")
    a = np.asarray(img, np.uint8)
    return a[:, :, ::-1].copy(), img.width, img.height  # RGB -> BGR


def write_bgr888(path: Path, bgr: np.ndarray) -> None:
    """写成未压缩 BGR888 + NORMAL 标志，并生成 mip 链"""
    h, w = bgr.shape[:2]
    vtf = VTF(w, h, version=(7, 4), flags=VTFFlags.NORMAL, fmt=ImageFormats.BGR888, bump_scale=1.0)
    vtf.get().copy_from(bgr.tobytes(), ImageFormats.BGR888)
    vtf.compute_mipmaps()
    with path.open("wb") as f:
        vtf.save(f)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--include-game", action="store_true",
                    help="把只存在于游戏目录、未入仓库的法线贴图也一起修（大多数老材质属于这种）")
    args = ap.parse_args()

    # 仓库里的先处理；老材质的法线只落在游戏目录，所以要 --include-game 才全覆盖
    paths = {p.name: p for p in sorted(REPO_MAT.glob("*_n.vtf"))}
    if args.include_game:
        for p in sorted(GAME_MAT.glob("*_n.vtf")):
            paths.setdefault(p.name, p)
    files = [p for n, p in sorted(paths.items())]
    if args.only:
        files = [f for f in files if f.name == args.only]
    print(f"待处理 {len(files)} 个法线贴图")
    todo, skip = [], []
    for f in files:
        with f.open("rb") as fh:
            v = VTF.read(fh)
        hasext = VTFFlags.HINT_DXT5 in v.flags
        if hasext and v.format.name == "DXT5":
            todo.append((f, v.format.name, v.width, v.height))
        else:
            skip.append((f.name, v.format.name, str(v.flags)))
    print(f"需重编码 {len(todo)} 个；已是正确口径 {len(skip)} 个")
    for n, fmt, fl in skip:
        print(f"  跳过 {n:26s} fmt={fmt} flags={fl}")
    if args.dry_run:
        for f, fmt, w, h in todo:
            print(f"  待转 {f.name:26s} {fmt} {w}x{h}")
        return

    BAK.mkdir(parents=True, exist_ok=True)
    total = 0
    for f, fmt, w, h in todo:
        bak = BAK / f.name
        if not bak.exists():
            shutil.copy2(f, bak)
        bgr, w2, h2 = read_largest_rgb(f)
        write_bgr888(f, bgr)
        g = GAME_MAT / f.name
        # 仓库里的原件要镜像到游戏目录；游戏目录独有的就原地改
        if g.exists() and g.resolve() != f.resolve():
            shutil.copy2(f, g)
        total += 1
        print(f"  完成 {f.name:26s} {fmt} {w}x{h} -> BGR888  {f.stat().st_size/1024:.0f}KB", flush=True)
    print(f"共重编码 {total} 个；原件备份在 {BAK}")


if __name__ == "__main__":
    main()