# -*- coding: utf-8 -*-
"""R98b：给 skyscraper_c3 再加 2 盏街口冷色填光。"""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

from srctools import Entity, VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
NAME = "skyscraper_c3"
VMF_PATH = CAMPAIGN / f"{NAME}.vmf"
BSP_PATH = CAMPAIGN / f"{NAME}.bsp"
GAME_PATH = GAME / "maps" / f"{NAME}.bsp"
LIGHTS = [
    (2000, 1250, 620, 190, 210, 235, 1000, 3.5),
    (500, 2200, 620, 190, 210, 235, 1000, 3.5),
]
KEY_LUMPS = ("LEAFS", "FACES", "LIGHTING", "LIGHTING_HDR", "VISIBILITY", "PAKFILE")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def make_ent(vmf_file, x, y, z, r, g, b, dist, bright) -> Entity:
    return Entity(vmf_file, keys={
        "classname": "light_dynamic",
        "origin": f"{x} {y} {z}",
        "_light": f"{r} {g} {b} 255",
        "distance": str(dist),
        "brightness": str(bright),
        "lightworld": "1",
        "style": "0",
    })


def main() -> int:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "maps" / f"r98b_skyscraper_c3_fill_{stamp}"
    backup.mkdir(parents=True)
    for src in (VMF_PATH, BSP_PATH, GAME_PATH):
        shutil.copy2(src, backup / f"{NAME}_{src.name}")

    vmf = VMF.parse(VMF_PATH)
    for spec in LIGHTS:
        vmf.entities.append(make_ent(vmf, *spec))

    bsp = BSP(str(BSP_PATH))
    before_keys = {k: sha(bsp.lumps[getattr(BSP_LUMPS, k)].data) for k in KEY_LUMPS}
    before_count = sum(1 for e in bsp.ents.entities if e["classname"] == "light_dynamic")
    for spec in LIGHTS:
        bsp.ents.entities.append(make_ent(bsp.ents, *spec))
    after_count = sum(1 for e in bsp.ents.entities if e["classname"] == "light_dynamic")

    temp_vmf = backup / f"{NAME}_after.vmf"
    temp_bsp = backup / f"{NAME}_after.bsp"
    with temp_vmf.open("w", encoding="cp1251", newline="\n") as f:
        vmf.export(f, inc_version=False)
    shutil.copy2(BSP_PATH, temp_bsp)
    bsp.filename = str(temp_bsp)
    bsp.save()

    check = BSP(str(temp_bsp))
    after_keys = {k: sha(check.lumps[getattr(BSP_LUMPS, k)].data) for k in KEY_LUMPS}
    if any(before_keys[k] != after_keys[k] for k in KEY_LUMPS):
        raise SystemExit("关键 lump 变了")
    if sum(1 for e in check.ents.entities if e["classname"] == "light_dynamic") != after_count:
        raise SystemExit("动态灯数量不符")

    shutil.copy2(temp_vmf, VMF_PATH)
    shutil.copy2(temp_bsp, BSP_PATH)
    shutil.copy2(temp_bsp, GAME_PATH)
    result = {
        "round": "R98b",
        "map": NAME,
        "backup": str(backup),
        "lights_before": before_count,
        "lights_after": after_count,
        "size": temp_bsp.stat().st_size,
        "sha256": sha(temp_bsp.read_bytes()),
        "game_sha256": sha(GAME_PATH.read_bytes()),
        "key_lumps_unchanged": True,
        "lights": LIGHTS,
    }
    (ROOT / "reports" / "r98b_skyscraper_c3_fill.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
