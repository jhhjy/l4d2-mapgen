# -*- coding: utf-8 -*-
"""R90 全图一致性：maze_c2 去室内雨；maze_alone/c3 补同款室内雾。"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from srctools.bsp import BSP
from srctools import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = ROOT / "maps" / "r90_maze_consistency"

FOG = {
    "origin": "0 0 0",
    "fogstart": "220",
    "fogend": "3800",
    "fogmaxdensity": "0.95",
    "fogcolor": "86 100 120",
    "fogcolor2": "86 100 120",
    "fogblend": "0",
    "farenable2": "0",
    "farz": "4200",
    "nearz": "16",
    "spawnflags": "1",
}


def clear_fog(ents):
    return [e for e in ents if e["classname"] != "env_fog_controller" or e.get("targetname") != "r90_maze_fog"]


def add_fog(bsp_or_vmf, is_vmf=False):
    if is_vmf:
        for e in list(bsp_or_vmf.entities):
            if e["classname"] == "env_fog_controller" and e.get("targetname") == "r90_maze_fog":
                bsp_or_vmf.entities.remove(e)
        e = bsp_or_vmf.create_ent("env_fog_controller", targetname="r90_maze_fog")
        for k, v in FOG.items():
            e[k] = v
    else:
        bsp_or_vmf.ents.entities = clear_fog(list(bsp_or_vmf.ents.entities))
        e = bsp_or_vmf.ents.create_ent("env_fog_controller", targetname="r90_maze_fog")
        for k, v in FOG.items():
            e[k] = v


def remove_indoor_rain(bsp, vmf):
    def bad(e):
        if e["classname"] == "func_precipitation" and e.get("targetname") == "rain":
            return True
        if e["classname"] == "ambient_generic" and e.get("targetname") == "r88_rain_loop":
            return True
        if e["classname"] == "env_soundscape" and e.get("soundscape") == "Soundscape.MazeRain":
            return True
        return False

    removed_bsp = [e for e in bsp.ents.entities if bad(e)]
    bsp.ents.entities = [e for e in bsp.ents.entities if not bad(e)]
    removed_vmf = [e for e in vmf.entities if bad(e)]
    vmf.entities = [e for e in vmf.entities if not bad(e)]
    return len(removed_bsp), len(removed_vmf)


def main():
    BACKUP.mkdir(parents=True, exist_ok=True)
    out = {}

    def resolve(name: str, suffix: str) -> Path:
        for base in (ROOT / "maps" / "campaign", ROOT / "maps"):
            p = base / f"{name}{suffix}"
            if p.exists():
                return p
        raise FileNotFoundError(f"{name}{suffix}")

    # c2：拆掉室内雨粒子、雨声、MazeRain 音景
    bsp_path = resolve("maze_c2", ".bsp")
    vmf_path = resolve("maze_c2", ".vmf")
    shutil.copy2(bsp_path, BACKUP / bsp_path.name)
    shutil.copy2(vmf_path, BACKUP / vmf_path.name)
    bsp = BSP(str(bsp_path))
    vmf = VMF.parse(vmf_path)
    rb, rv = remove_indoor_rain(bsp, vmf)
    bsp.save(str(bsp_path))
    vmf_path.write_text(vmf.export(inc_version=False), encoding="cp1251")
    shutil.copy2(bsp_path, GAME / "maps" / "maze_c2.bsp")
    out["maze_c2"] = {
        "removed_bsp": rb, "removed_vmf": rv,
        "entities": len(bsp.ents.entities), "props": len(bsp.props),
        "bytes": bsp_path.stat().st_size,
    }

    # c1/c3：补同款雾控制器
    for name in ("maze_alone", "maze_c3"):
        bsp_path = resolve(name, ".bsp")
        vmf_path = resolve(name, ".vmf")
        shutil.copy2(bsp_path, BACKUP / bsp_path.name)
        shutil.copy2(vmf_path, BACKUP / vmf_path.name)
        bsp = BSP(str(bsp_path))
        vmf = VMF.parse(vmf_path)
        add_fog(bsp)
        add_fog(vmf, is_vmf=True)
        bsp.save(str(bsp_path))
        vmf_path.write_text(vmf.export(inc_version=False), encoding="cp1251")
        shutil.copy2(bsp_path, GAME / "maps" / f"{name}.bsp")
        out[name] = {
            "entities": len(bsp.ents.entities), "props": len(bsp.props),
            "bytes": bsp_path.stat().st_size,
        }

    report = ROOT / "reports" / "compile_test" / "r90_maze_consistency.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
