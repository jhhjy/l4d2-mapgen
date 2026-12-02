# -*- coding: utf-8 -*-
"""R99h：把 5 盏 light_dynamic 抬到 street_lamp01 真实灯头高度。

审计发现每个 street_lamp01 在地图里都自带烘焙 light：
- 灯杆 prop origin z=386
- 烘焙灯 origin z=618（+232）
- 颜色 255 226 178，distance 760
上一轮动态灯在 z=520，比灯头低 98，光池会从灯杆中段冒出来。
本脚本只改这 5 盏灯的 z、颜色、distance、brightness，不动几何/光照 lump。
"""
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
COLOR = "255 226 178 255"
DISTANCE = "760"
BRIGHTNESS = "6"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def fix_light(e) -> None:
    x, y, _z = e["origin"].split()
    e["origin"] = f"{x} {y} 618"
    e["_light"] = COLOR
    e["distance"] = DISTANCE
    e["brightness"] = BRIGHTNESS


def main() -> int:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "maps" / f"r99h_skyscraper_c3_lamphead_{stamp}"
    backup.mkdir(parents=True)
    for src in (VMF_PATH, BSP_PATH, GAME_PATH):
        shutil.copy2(src, backup / f"{NAME}_{src.name}")

    vmf = VMF.parse(VMF_PATH)
    vmf_lights = [e for e in vmf.entities if e["classname"] == "light_dynamic"]
    if len(vmf_lights) != 5:
        raise SystemExit(f"VMF light_dynamic 数量异常 {len(vmf_lights)}")
    for e in vmf_lights:
        fix_light(e)

    bsp = BSP(str(BSP_PATH))
    before_keys = {k: sha(bsp.lumps[getattr(BSP_LUMPS, k)].data) for k in KEY_LUMPS}
    bsp_lights = [e for e in bsp.ents.entities if e["classname"] == "light_dynamic"]
    if len(bsp_lights) != 5:
        raise SystemExit(f"BSP light_dynamic 数量异常 {len(bsp_lights)}")
    for e in bsp_lights:
        fix_light(e)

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
    keep = [e for e in check.ents.entities if e["classname"] == "light_dynamic"]
    if len(keep) != 5:
        raise SystemExit(f"复验 light 数量 {len(keep)}")
    if any(e["origin"].split()[2] != "618" or e["brightness"] != "6" or e["distance"] != "760" for e in keep):
        raise SystemExit("灯参数没有按灯头写回")

    shutil.copy2(temp_vmf, VMF_PATH)
    shutil.copy2(temp_bsp, BSP_PATH)
    shutil.copy2(temp_bsp, GAME_PATH)
    result = {
        "round": "R99h",
        "map": NAME,
        "backup": str(backup),
        "lights": len(keep),
        "z": 618,
        "color": COLOR,
        "distance": DISTANCE,
        "brightness": 6,
        "origins": [e["origin"] for e in keep],
        "size": temp_bsp.stat().st_size,
        "sha256": sha(temp_bsp.read_bytes()),
        "game_sha256": sha(GAME_PATH.read_bytes()),
        "key_lumps_unchanged": True,
    }
    (ROOT / "reports" / "r99h_skyscraper_c3_lamphead.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
