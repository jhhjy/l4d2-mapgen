# -*- coding: utf-8 -*-
"""
r517_veg_proxy.py —— 任务4：草/灌/树三族碰撞代理（$concave + 简化凸包）低成本编译

本批边界：只做到「每族有 .phy + studiomdl ERROR=0 + 代理三角数达标」。
引擎内 vcollide 阻挡与实机目视合并到一次进图，本批不开游戏。

做法：
1. 每族取一个代表参考体（既有渲染 SMD，仅作显示体，不改动）；
2. 生成一个低多边形八棱柱碰撞代理 SMD（草/灌包整丛，树只包主干、枝叶不碰）；
3. QC 挂 $collisionmodel($concave)，调 W.compile_model 编译；
4. 收 ERROR 计数、.phy 落盘、代理三角数与上限（草≤40 / 灌≤80 / 树≤150）比对。
"""
from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r517_smd_writer as W  # noqa: E402

# D 盘重型临时区（代理编译 staging）
STAGE_ROOT = Path(r"D:\r517_staging\proxy")

# 三族代理配置：参考体、代理半径/高、三角上限、产物 modelname
# 树按任务口径只包主干（radius 小、到主干顶），枝叶不进碰撞。
PROXIES = [
    {
        "family": "grass",
        "ref": r"D:\r517_staging\veg\r517_grass_01\r517_grass_01.smd",
        "radius": 15.0, "height": 46.0, "cap": 40,
        "modelname": "test/r517_proxy_grass.mdl",
        "material": "r517_grass",
    },
    {
        "family": "shrub",
        "ref": r"D:\r517_staging\veg\r517_shrub_01\r517_shrub_01.smd",
        "radius": 26.0, "height": 40.0, "cap": 80,
        "modelname": "test/r517_proxy_shrub.mdl",
        "material": "r517_shrub",
    },
    {
        "family": "tree",
        "ref": r"D:\r517_staging\veg\r517_tree_01\r517_tree_01.smd",
        "radius": 7.0, "height": 72.0, "cap": 150,
        "modelname": "test/r517_proxy_tree.mdl",
        "material": "r517_tree",
    },
]

SIDES = 8  # 八棱柱边数


def extents_of(ref_smd: Path) -> dict:
    """粗读参考 SMD 的 x/y/z 包围盒（只取前三个坐标分量，不分辨字段顺序）。"""
    xs, ys, zs = [], [], []
    for ln in ref_smd.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = ln.split()
        if len(parts) < 4 or not parts[0].lstrip("-").isdigit():
            continue
        try:
            xs.append(float(parts[1])); ys.append(float(parts[2])); zs.append(float(parts[3]))
        except ValueError:
            continue
    if not xs:
        return {}
    return {
        "x": [round(min(xs), 3), round(max(xs), 3)],
        "y": [round(min(ys), 3), round(max(ys), 3)],
        "z": [round(min(zs), 3), round(max(zs), 3)],
    }


def octagon_prism_smd(radius: float, height: float, material: str) -> tuple[str, int]:
    """
    生成八棱柱碰撞代理 SMD（底 z=0、顶 z=height，中心在原点）。
    顶点行用官方 pos-normal-UV 列序；UV 占位 0,0。
    返回 (SMD 文本, 三角数)。
    """
    # 上下 8 个环点
    bottom, top = [], []
    for k in range(SIDES):
        a = 2.0 * math.pi * k / SIDES
        x, y = radius * math.cos(a), radius * math.sin(a)
        bottom.append((x, y, 0.0))
        top.append((x, y, height))

    lines = ["version 1", "nodes", '0 "root" -1', "end",
             "skeleton", "time 0", "0 0 0 0 0 0 0", "end", "triangles"]
    tri_count = 0

    def vline(x, y, z, nx, ny, nz):
        # 官方列序：bone x y z nx ny nz u v（UV 占位）
        lines.append(
            f"0 {x:.4f} {y:.4f} {z:.4f} {nx:.4f} {ny:.4f} {nz:.4f} 0.0000 0.0000"
        )

    # 侧壁：相邻两环点成 quad，拆 2 三角，法线径向
    for k in range(SIDES):
        k2 = (k + 1) % SIDES
        b0, b1 = bottom[k], bottom[k2]
        t0, t1 = top[k], top[k2]
        ang_mid = 2.0 * math.pi * (k + 0.5) / SIDES
        nx, ny = math.cos(ang_mid), math.sin(ang_mid)
        lines.append(material)
        vline(*b0, nx, ny, 0.0); vline(*b1, nx, ny, 0.0); vline(*t1, nx, ny, 0.0)
        lines.append(material)
        vline(*b0, nx, ny, 0.0); vline(*t1, nx, ny, 0.0); vline(*t0, nx, ny, 0.0)
        tri_count += 2

    # 顶盖：扇面，法线 +z（每个三角前已在循环内写材质头，勿再前置一个空材质）
    cx, cy = 0.0, 0.0
    for k in range(SIDES):
        k2 = (k + 1) % SIDES
        lines.append(material)
        vline(cx, cy, height, 0.0, 0.0, 1.0)
        vline(*top[k], 0.0, 0.0, 1.0)
        vline(*top[k2], 0.0, 0.0, 1.0)
        tri_count += 1

    # 底盖：扇面，法线 -z（每个三角前已在循环内写材质头，勿再前置一个空材质）
    for k in range(SIDES):
        k2 = (k + 1) % SIDES
        lines.append(material)
        vline(cx, cy, 0.0, 0.0, 0.0, -1.0)
        vline(*bottom[k2], 0.0, 0.0, -1.0)
        vline(*bottom[k], 0.0, 0.0, -1.0)
        tri_count += 1

    lines.append("end")
    return "\n".join(lines) + "\n", tri_count


def build_one(cfg: dict) -> dict:
    fam = cfg["family"]
    stage = STAGE_ROOT / fam
    stage.mkdir(parents=True, exist_ok=True)

    # 复制参考体到 staging（$body 同目录解析）
    ref_name = f"proxy_{fam}_ref.smd"
    shutil.copy2(cfg["ref"], stage / ref_name)

    # 生成碰撞代理 SMD
    phys_text, proxy_tris = octagon_prism_smd(cfg["radius"], cfg["height"], cfg["material"])
    phys_name = f"proxy_{fam}_phys.smd"
    (stage / phys_name).write_text(phys_text, encoding="utf-8", newline="\n")

    # QC：静态道具 + $collisionmodel($concave)
    qc_text = "\n".join([
        f'$modelname "{cfg["modelname"]}"',
        "$staticprop",
        '$surfaceprop "wood"',
        '$cdmaterials "models/props_r517_veg/"',
        f'$body "studio" "{ref_name}"',
        f'$sequence "idle" {{ "{ref_name}" fps 1 }}',
        f'$collisionmodel "{phys_name}" {{',
        "    $mass 5.0",
        "    $concave",
        "}",
        "",
    ])
    qc_path = stage / f"proxy_{fam}.qc"
    qc_path.write_text(qc_text, encoding="utf-8", newline="\n")

    # 编译
    log_path = stage / f"proxy_{fam}_build.log"
    rc, errs, _ = W.compile_model(qc_path, log_path)

    # 检查 gamedir 产物 .phy
    phy = W.L4D_GAME / "models" / "test" / (Path(cfg["modelname"]).stem + ".phy")
    return {
        "family": fam,
        "rc": rc,
        "errors": errs,
        "proxy_triangles": proxy_tris,
        "cap": cfg["cap"],
        "cap_ok": proxy_tris <= cfg["cap"],
        "phy_exists": phy.exists(),
        "phy_size": phy.stat().st_size if phy.exists() else 0,
        "ref_extents": extents_of(Path(cfg["ref"])),
        "log": str(log_path),
        "stage": str(stage),
    }


def main() -> int:
    rows = [build_one(c) for c in PROXIES]
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
