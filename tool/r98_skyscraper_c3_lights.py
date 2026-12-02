# -*- coding: utf-8 -*-
"""R98：给 skyscraper_c3 加 5 盏运行期街灯补光。

只加 light_dynamic，不改烘焙 lightmap，不改几何/NAV。
位置取现有街灯带附近，暖色 255 190 130，距离 950，亮度 4。
"""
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

# (x, y, z, r, g, b, distance, brightness)
LIGHTS = [
    (-1237, 2043, 560, 255, 190, 130, 950, 4),
    (-1456, 2188, 560, 255, 190, 130, 950, 4),
    (-1016, 1982, 560, 255, 190, 130, 950, 4),
    (500, 2200, 560, 255, 200, 145, 1000, 4),
    (1500, 2400, 560, 255, 200, 145, 1000, 4),
]
KEY_LUMPS = ("LEAFS", "FACES", "LIGHTING", "LIGHTING_HDR", "VISIBILITY", "PAKFILE")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def make_ent(vmf_file, x, y, z, r, g, b, dist, bright) -> Entity:
    """按 srctools 的 VMF 父对象构造实体，给 VMF 或 BSP 的 entities 用。"""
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
    backup = ROOT / "maps" / f"r98_skyscraper_c3_lights_{stamp}"
    backup.mkdir(parents=True)
    for src in (VMF_PATH, BSP_PATH, GAME_PATH):
        shutil.copy2(src, backup / f"{NAME}_{src.name}")

    vmf = VMF.parse(VMF_PATH)
    before_vmf_lights = sum(1 for e in vmf.entities if e["classname"] == "light_dynamic")
    for spec in LIGHTS:
        vmf.entities.append(make_ent(vmf, *spec))
    after_vmf_lights = sum(1 for e in vmf.entities if e["classname"] == "light_dynamic")

    bsp = BSP(str(BSP_PATH))
    before_keys = {k: sha(bsp.lumps[getattr(BSP_LUMPS, k)].data) for k in KEY_LUMPS}
    before_bsp_lights = sum(1 for e in bsp.ents.entities if e["classname"] == "light_dynamic")
    for spec in LIGHTS:
        bsp.ents.entities.append(make_ent(bsp.ents, *spec))
    after_bsp_lights = sum(1 for e in bsp.ents.entities if e["classname"] == "light_dynamic")

    temp_vmf = backup / f"{NAME}_after.vmf"
    temp_bsp = backup / f"{NAME}_after.bsp"
    with temp_vmf.open("w", encoding="cp1251", newline="\n") as f:
        vmf.export(f, inc_version=False)
    shutil.copy2(BSP_PATH, temp_bsp)
    bsp.filename = str(temp_bsp)
    bsp.save()

    check = BSP(str(temp_bsp))
    after_keys = {k: sha(check.lumps[getattr(BSP_LUMPS, k)].data) for k in KEY_LUMPS}
    changed = [k for k in KEY_LUMPS if before_keys[k] != after_keys[k]]
    if changed:
        raise SystemExit(f"关键 lump 变了 {changed}")
    if sum(1 for e in check.ents.entities if e["classname"] == "light_dynamic") != after_bsp_lights:
        raise SystemExit("BSP 复验动态灯数量不符")

    shutil.copy2(temp_vmf, VMF_PATH)
    shutil.copy2(temp_bsp, BSP_PATH)
    shutil.copy2(temp_bsp, GAME_PATH)
    result = {
        "round": "R98",
        "map": NAME,
        "backup": str(backup),
        "lights_before": before_bsp_lights,
        "lights_after": after_bsp_lights,
        "vmf_lights_after": after_vmf_lights,
        "size": temp_bsp.stat().st_size,
        "sha256": sha(temp_bsp.read_bytes()),
        "game_sha256": sha(GAME_PATH.read_bytes()),
        "key_lumps_unchanged": True,
        "lights": LIGHTS,
    }
    (ROOT / "reports" / "r98_skyscraper_c3_lights.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
