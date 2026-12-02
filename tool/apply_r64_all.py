# -*- coding: utf-8 -*-
"""第64轮：15 图全量视觉优化。

第一批先做三件不会碰几何/碰撞的事：
1. 按地图类型重设 tonemap 曝光（城市/地铁/迷宫/海岛分开）；
2. 冷却地铁、迷宫的雾色，减轻室内发棕；
3. 删掉出生点 200 单位内的杂草实体，解决一进图草叶糊脸。

所有改动写进 BSP 的 entity lump，不改 world brush、不改 PVS/NAV。
原 BSP 备份在 maps/r64_bsp_backup。
"""
from __future__ import annotations

import argparse
import math
import shutil
from pathlib import Path

from srctools.bsp import BSP
from srctools.vmf import Entity, Output

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
MAPS = ROOT / "maps"
BACKUP = MAPS / "r64_bsp_backup"

CITY = {"skyscraper_c1", "skyscraper_c2", "skyscraper_c3"}
METRO = {"metro_c1", "metro_c2", "metro_c3"}
MAZE = {"maze_alone", "maze_c2", "maze_c3"}
ISLAND = {"island_c1", "island_c2", "island_c3"}
WHEAT = {"wheat_c1", "wheat_c2", "wheat_c3"}
ALL_MAPS = sorted(CITY | METRO | MAZE | ISLAND | WHEAT)

# 曝光区间：城市原来 0.3~1.0 太黑，地铁 0.6~2.0 偏闷，迷宫没有控制器。
EXPOSURE = {
    **{m: (0.55, 1.45) for m in CITY},
    **{m: (0.90, 2.50) for m in METRO},
    **{m: (0.70, 1.80) for m in MAZE},
    **{m: (0.85, 1.70) for m in ISLAND},
    **{m: (1.25, 2.40) for m in WHEAT},
}

FOG = {
    **{m: ("150 156 168", "150 156 168") for m in CITY},
    "metro_c1": ("124 136 148", "124 136 148"),
    "metro_c2": ("112 124 136", "112 124 136"),
    "metro_c3": ("112 124 136", "112 124 136"),
    **{m: ("98 110 132", "98 110 132") for m in MAZE},
    **{m: ("176 200 216", "176 200 216") for m in ISLAND},
    **{m: ("226 219 199", "226 219 199") for m in WHEAT},
}


def src(name: str) -> Path:
    p = CAMPAIGN / f"{name}.bsp"
    return p if p.exists() else MAPS / f"{name}.bsp"


def player_starts(ents):
    out = []
    for ent in ents:
        if str(ent.get("classname", "")) != "info_player_start":
            continue
        try:
            x, y, z = map(float, str(ent["origin"]).split())
        except Exception:
            continue
        out.append((x, y, z))
    return out


def remove_spawn_weeds(ents, starts, radius=420.0):
    removed = 0
    for ent in list(ents):
        tn = str(ent.get("targetname", ""))
        if not tn.startswith("og_weed_"):
            continue
        try:
            x, y, z = map(float, str(ent["origin"]).split())
        except Exception:
            continue
        if any(math.hypot(x - sx, y - sy) < radius for sx, sy, _ in starts):
            ents.remove(ent)  # ents 必须是 bsp.ents.entities 本体，不能是副本
            removed += 1
    return removed


def patch_outputs(ents, targets, lo, hi):
    changed = 0
    for ent in ents:
        for out in list(getattr(ent, "outputs", [])):
            if out.target not in targets:
                continue
            if out.input == "SetAutoExposureMin":
                out.params = f"{lo:.2f}"
                changed += 1
            elif out.input == "SetAutoExposureMax":
                out.params = f"{hi:.2f}"
                changed += 1
    return changed


def ensure_tonemap(ents, vmf, lo, hi):
    targets = {str(e.get("targetname", "")) for e in ents
               if str(e.get("classname", "")) == "env_tonemap_controller"}
    for ent in ents:
        for out in getattr(ent, "outputs", []):
            if out.input in {"SetAutoExposureMin", "SetAutoExposureMax"}:
                targets.add(out.target)
    if targets:
        return targets, 0

    targ = "r64_tonemap"
    ents.append(Entity(vmf, {
        "classname": "env_tonemap_controller",
        "targetname": targ,
    }))
    logic = Entity(vmf, {"classname": "logic_auto"})
    logic.outputs.append(Output("OnMapSpawn", targ, "SetAutoExposureMin", f"{lo:.2f}"))
    logic.outputs.append(Output("OnMapSpawn", targ, "SetAutoExposureMax", f"{hi:.2f}"))
    logic.outputs.append(Output("OnMapSpawn", targ, "SetTonemapRate", "0.25"))
    ents.append(logic)
    return {targ}, 3


def patch_fog(ents, color):
    changed = 0
    for ent in ents:
        if str(ent.get("classname", "")) != "env_fog_controller":
            continue
        ent["fogcolor"] = color
        ent["fogcolor2"] = color
        changed += 1
    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--no-spawn-clean", action="store_true")
    ap.add_argument("--spawn-radius", type=float, default=420.0)
    ap.add_argument("--lo", type=float)
    ap.add_argument("--hi", type=float)
    args = ap.parse_args()
    names = [args.only] if args.only else ALL_MAPS
    BACKUP.mkdir(parents=True, exist_ok=True)

    for name in names:
        if name not in ALL_MAPS:
            raise SystemExit(f"unknown map {name}")
        path = src(name)
        bak = BACKUP / f"{name}.bsp"
        if bak.exists():
            shutil.copy2(bak, path)
        else:
            shutil.copy2(path, bak)

        bsp = BSP(path)
        ents = bsp.ents.entities  # 本体，删除实体才写回 BSP
        lo, hi = EXPOSURE[name]
        if args.lo is not None:
            lo = args.lo
        if args.hi is not None:
            hi = args.hi
        targets, added = ensure_tonemap(ents, bsp.ents, lo, hi)
        changed = patch_outputs(ents, targets, lo, hi)
        starts = player_starts(ents)
        removed = 0 if args.no_spawn_clean else remove_spawn_weeds(ents, starts, args.spawn_radius)
        fog_changed = patch_fog(ents, FOG[name][0])
        bsp.save()
        print(f"{name}: tonemap {lo:.2f}/{hi:.2f} changed={changed} added={added} "
              f"spawn_weeds_removed={removed} fog={fog_changed} starts={len(starts)}")


if __name__ == "__main__":
    main()
