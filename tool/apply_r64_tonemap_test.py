# -*- coding: utf-8 -*-
"""第64轮曝光试点：只改指定地图 BSP 的 tonemap 输出，用于实机对比。"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from srctools.bsp import BSP
from srctools.vmf import Entity, Output

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
MAPS = ROOT / "maps"
BACKUP = MAPS / "r64_bsp_backup"

PILOT = {
    "metro_c1": (0.90, 2.50),
    "skyscraper_c1": (0.55, 1.45),
    "maze_alone": (0.70, 1.80),
    "island_c1": (0.85, 1.70),
}


def src(name: str) -> Path:
    p = CAMPAIGN / f"{name}.bsp"
    return p if p.exists() else MAPS / f"{name}.bsp"


def patch_outputs(ents, target_names, lo, hi):
    changed = 0
    for ent in ents:
        for out in list(getattr(ent, "outputs", [])):
            if out.target not in target_names:
                continue
            if out.input == "SetAutoExposureMin":
                out.params = f"{lo:.2f}"
                changed += 1
            elif out.input == "SetAutoExposureMax":
                out.params = f"{hi:.2f}"
                changed += 1
    return changed


def ensure_tonemap(ents, name, lo, hi):
    """没有 tonemap 的地图补一个控制器 + logic_auto 输出。"""
    targets = {str(e.get("targetname", "")) for e in ents
               if str(e.get("classname", "")) == "env_tonemap_controller"}
    for ent in ents:
        if str(ent.get("classname", "")) == "logic_auto":
            for out in getattr(ent, "outputs", []):
                if out.input in {"SetAutoExposureMin", "SetAutoExposureMax"}:
                    targets.add(out.target)
    if targets:
        return sorted(targets), 0

    targ = "r64_tonemap"
    ents.append(Entity(None, {
        "classname": "env_tonemap_controller",
        "targetname": targ,
    }))
    logic = Entity(None, {"classname": "logic_auto"})
    logic.outputs.append(Output("OnMapSpawn", targ, "SetAutoExposureMin", f"{lo:.2f}"))
    logic.outputs.append(Output("OnMapSpawn", targ, "SetAutoExposureMax", f"{hi:.2f}"))
    logic.outputs.append(Output("OnMapSpawn", targ, "SetTonemapRate", "0.25"))
    ents.append(logic)
    return [targ], 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("map", choices=sorted(PILOT))
    args = ap.parse_args()
    name = args.map
    BACKUP.mkdir(parents=True, exist_ok=True)
    src_path = src(name)
    bak = BACKUP / f"{name}.bsp"
    if not bak.exists():
        shutil.copy2(src_path, bak)
    bsp = BSP(src_path)
    ents = list(bsp.ents.entities)
    lo, hi = PILOT[name]
    targets, added = ensure_tonemap(ents, name, lo, hi)
    changed = patch_outputs(ents, set(targets), lo, hi)
    bsp.save()
    print(f"{name}: targets={targets} changed={changed} added={added} -> {lo:.2f}/{hi:.2f}")


if __name__ == "__main__":
    main()
