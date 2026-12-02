# -*- coding: utf-8 -*-
"""R98c：把 skyscraper_c3 的 7 盏 light_dynamic 亮度提到官方推荐 8。"""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
NAME = "skyscraper_c3"
VMF_PATH = CAMPAIGN / f"{NAME}.vmf"
BSP_PATH = CAMPAIGN / f"{NAME}.bsp"
GAME_PATH = GAME / "maps" / f"{NAME}.bsp"
KEY_LUMPS = ("LEAFS", "FACES", "LIGHTING", "LIGHTING_HDR", "VISIBILITY", "PAKFILE")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "maps" / f"r98c_skyscraper_c3_bright8_{stamp}"
    backup.mkdir(parents=True)
    for src in (VMF_PATH, BSP_PATH, GAME_PATH):
        shutil.copy2(src, backup / f"{NAME}_{src.name}")

    vmf = VMF.parse(VMF_PATH)
    vmf_lights = [e for e in vmf.entities if e["classname"] == "light_dynamic"]
    if len(vmf_lights) != 7:
        raise SystemExit(f"VMF 动态灯数量异常 {len(vmf_lights)}")
    for e in vmf_lights:
        e["brightness"] = "8"

    bsp = BSP(str(BSP_PATH))
    before_keys = {k: sha(bsp.lumps[getattr(BSP_LUMPS, k)].data) for k in KEY_LUMPS}
    bsp_lights = [e for e in bsp.ents.entities if e["classname"] == "light_dynamic"]
    if len(bsp_lights) != 7:
        raise SystemExit(f"BSP 动态灯数量异常 {len(bsp_lights)}")
    for e in bsp_lights:
        e["brightness"] = "8"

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
    if sum(1 for e in check.ents.entities if e["classname"] == "light_dynamic") != 7:
        raise SystemExit("动态灯数量不符")

    shutil.copy2(temp_vmf, VMF_PATH)
    shutil.copy2(temp_bsp, BSP_PATH)
    shutil.copy2(temp_bsp, GAME_PATH)
    result = {
        "round": "R98c",
        "map": NAME,
        "backup": str(backup),
        "lights": 7,
        "brightness": 8,
        "size": temp_bsp.stat().st_size,
        "sha256": sha(temp_bsp.read_bytes()),
        "game_sha256": sha(GAME_PATH.read_bytes()),
        "key_lumps_unchanged": True,
    }
    (ROOT / "reports" / "r98c_skyscraper_c3_bright8.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
