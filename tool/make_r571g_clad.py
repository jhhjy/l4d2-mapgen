# -*- coding: utf-8 -*-
# 【R571g】塔楼幕墙层间窗槛墙 / 转角巨柱包板专用「深灰石墨铝板」材质生成器。
# 背景：R571f 的转角巨柱与新增层间带沿用 metal_panel（浅灰拉丝钢），在暖色黄昏光下仍偏米灰，
#       远看仍像裸露混凝土骨架；改用深炭灰金属板（明度明显低于玻璃高光与内墙），
#       与蓝灰玻璃幕墙形成「深色横竖分格 + 通透蓝玻璃」的现代塔楼立面。
# 产物：materials/coord2map/tower_clad.vtf/_n.vtf/.vmt + tower_clad_preview.png，并同步部署游戏目录。
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
GAME_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map")
REPO_MAT = REPO / "materials" / "coord2map"
sys.path.insert(0, str(HERE))
from hq_r565_to_vtf import build_vmt, write_vtf  # noqa: E402 复用已验证的 VTF/VMT 落盘口径

NAME = "tower_clad"


def make_albedo(size: int = 1024) -> Image.Image:
    """深炭灰铝板：2×2 大板分缝 + 细竖向拉丝 + 轻微板面明暗差。"""
    rng = np.random.default_rng(571_007)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    base = np.full((size, size), 44.0, np.float32)          # 深石墨底色（0–255）
    # 每块板略有明暗差（2×2 板，缝在 0/512）
    panel = (np.floor(xx / (size // 2)).astype(int) + 2 * np.floor(yy / (size // 2)).astype(int))
    tone = np.array([0.0, 3.0, -2.0, 2.0], np.float32)[panel % 4]
    base += tone
    # 竖向拉丝：沿 x 高频随机、沿 y 拉长
    streak = rng.normal(0.0, 1.0, (size, 64)).astype(np.float32)
    streak = np.repeat(streak, size // 64, axis=1)
    streak = np.cumsum(streak, axis=0) / 32.0                # 让纹理有轻微纵向条纹连续感
    streak = (streak - streak.mean()) * 2.2
    base += streak
    # 细噪点（金属漆颗粒）
    base += rng.normal(0.0, 1.4, (size, size)).astype(np.float32)
    # 板缝：4px 深槽（更暗），靠近缝处有 1px 亮边
    seam = ((xx % (size // 2)) < 4) | ((yy % (size // 2)) < 4)
    base[seam] -= 20.0
    # 冷调石墨色（B 略高于 R）
    rgb = np.zeros((size, size, 3), np.float32)
    rgb[..., 0] = base * 0.92
    rgb[..., 1] = base * 0.98
    rgb[..., 2] = base * 1.10
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


def make_normal(size: int = 1024) -> Image.Image:
    """切线空间法线（DirectX G 向下）：整体平坦，板缝处轻微下凹，拉丝方向微起伏。"""
    rng = np.random.default_rng(571_008)
    nx = rng.normal(0.0, 0.035, (size, size)).astype(np.float32)
    ny = rng.normal(0.0, 0.025, (size, size)).astype(np.float32)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    # 板缝斜坡（缝左侧法线指向 +x / 下侧 +y，形成浅槽）
    dx = np.minimum(xx % (size // 2), (size // 2) - (xx % (size // 2)))
    dy = np.minimum(yy % (size // 2), (size // 2) - (yy % (size // 2)))
    nx += np.clip(6.0 - dx, 0, 6) / 6.0 * 0.35
    ny += np.clip(6.0 - dy, 0, 6) / 6.0 * 0.35
    nz = np.sqrt(np.clip(1.0 - nx * nx - ny * ny, 0.05, 1.0))
    rgb = np.stack([(nx * 0.5 + 0.5) * 255.0, (ny * 0.5 + 0.5) * 255.0, (nz * 0.5 + 0.5) * 255.0], -1)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


def main() -> None:
    alb = make_albedo()
    nrm = make_normal()
    spec = {"surfaceprop": "metal", "kind": "metal", "phong": (26, 0.20, (0.46, 0.50, 0.58))}
    REPO_MAT.mkdir(parents=True, exist_ok=True)
    GAME_MAT.mkdir(parents=True, exist_ok=True)
    for out_dir in (REPO_MAT, GAME_MAT):
        write_vtf(out_dir / f"{NAME}.vtf", alb, normal=False)
        write_vtf(out_dir / f"{NAME}_n.vtf", nrm, normal=True)
        (out_dir / f"{NAME}.vmt").write_text(build_vmt(NAME, spec), encoding="ascii")
    alb.resize((256, 256)).save(REPO_MAT / f"{NAME}_preview.png")
    g = np.asarray(alb.convert("L"), np.float32)
    print("tower_clad VTF 1024x1024 luma mean=%.1f min=%.0f max=%.0f" % (g.mean(), g.min(), g.max()))
    print("deployed ->", GAME_MAT / f"{NAME}.vtf")


if __name__ == "__main__":
    main()