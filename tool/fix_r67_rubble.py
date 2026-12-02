# -*- coding: utf-8 -*-
"""第67轮：把加载失败的 floor_rubble1 静态道具换成可用模型。

vbsp -onlyprops 证实 models/props_debris/floor_rubble1.mdl 加载失败，
迷宫 c2/c3 各 111 条、迷宫 c1 111 条、地铁 1/1/2 条会被编译器丢弃。
统一替换为 models/props_debris/concrete_chunk01a.mdl，BSP 与 VMF 同步。
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
MAPS = ROOT / "maps"
BACKUP_BSP = MAPS / "r67_bsp_backup"
BACKUP_VMF = MAPS / "r67_vmf_backup"

OLD = "models/props/debris/floor_rubble1.mdl"
OLDS = [OLD, "models/props_debris/concrete_chunk01a.mdl", "models/props_debris/debris_brick01.mdl"]
NEW = "models/props_debris/floor_rubble1.mdl"
TARGETS = ["maze_alone", "maze_c2", "maze_c3", "metro_c1", "metro_c2", "metro_c3"]


def bsp_path(name: str) -> Path:
    p = CAMPAIGN / f"{name}.bsp"
    return p if p.exists() and name not in {"maze_alone", "maze_c2", "maze_c3"} else MAPS / f"{name}.bsp"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    BACKUP_BSP.mkdir(parents=True, exist_ok=True)
    BACKUP_VMF.mkdir(parents=True, exist_ok=True)

    for name in TARGETS:
        path = bsp_path(name)
        bsp = BSP(path)
        n = sum(1 for p in bsp.props if p.model in OLDS)
        if n and not args.dry_run:
            if not (BACKUP_BSP / f"{name}.bsp").exists():
                shutil.copy2(path, BACKUP_BSP / f"{name}.bsp")
            for p in bsp.props:
                if p.model in OLDS:
                    p.model = NEW
            bsp.save()

        vmf = CAMPAIGN / f"{name}.vmf"
        text = vmf.read_text(encoding="utf-8", errors="ignore")
        vn = sum(text.count(f'"{old}"') for old in OLDS)
        if vn and not args.dry_run:
            if not (BACKUP_VMF / f"{name}.vmf").exists():
                shutil.copy2(vmf, BACKUP_VMF / f"{name}.vmf")
            for old in OLDS:
                text = text.replace(f'"{old}"', f'"{NEW}"')
            vmf.write_text(text, encoding="utf-8")
        print(f"{name}: bsp_props={n} vmf_props={vn} -> {NEW}")


if __name__ == "__main__":
    main()
