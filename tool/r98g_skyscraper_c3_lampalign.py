# -*- coding: utf-8 -*-
"""R98g：把 5 盏 light_dynamic 对到真实 street_lamp01 灯杆坐标。

只改 origin/brightness，不新增灯具；避免地面出现无灯杆的孤立圆形光斑。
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
# 全部取自地图内真实 street_lamp01 的 prop origin，z 取灯头高度 520
LAMP_ORIGINS = [
    (-1392.6, 1809.31, 520),
    (-1611.55, 1954.95, 520),
    (-463.42, 1961.27, 520),
    (455.01, 1927.05, 520),
    (1297.03, 1527.69, 520),
]
KEY_LUMPS = ("LEAFS", "FACES", "LIGHTING", "LIGHTING_HDR", "VISIBILITY", "PAKFILE")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "maps" / f"r98g_skyscraper_c3_lampalign_{stamp}"
    backup.mkdir(parents=True)
    for src in (VMF_PATH, BSP_PATH, GAME_PATH):
        shutil.copy2(src, backup / f"{NAME}_{src.name}")

    vmf = VMF.parse(VMF_PATH)
    vmf_lights = [e for e in vmf.entities if e["classname"] == "light_dynamic"]
    if len(vmf_lights) != 5:
        raise SystemExit(f"VMF light_dynamic 数量异常 {len(vmf_lights)}")
    for e, (x, y, z) in zip(vmf_lights, LAMP_ORIGINS):
        e["origin"] = f"{x} {y} {z}"
        e["brightness"] = "8"

    bsp = BSP(str(BSP_PATH))
    before_keys = {k: sha(bsp.lumps[getattr(BSP_LUMPS, k)].data) for k in KEY_LUMPS}
    bsp_lights = [e for e in bsp.ents.entities if e["classname"] == "light_dynamic"]
    if len(bsp_lights) != 5:
        raise SystemExit(f"BSP light_dynamic 数量异常 {len(bsp_lights)}")
    for e, (x, y, z) in zip(bsp_lights, LAMP_ORIGINS):
        e["origin"] = f"{x} {y} {z}"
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
    keep = [e for e in check.ents.entities if e["classname"] == "light_dynamic"]
    if len(keep) != 5 or any(e["brightness"] != "8" for e in keep):
        raise SystemExit(f"复验失败 {len(keep)}")
    if [e["origin"] for e in keep] != [f"{x} {y} {z}" for x, y, z in LAMP_ORIGINS]:
        raise SystemExit("灯位没有按灯杆坐标写回")

    shutil.copy2(temp_vmf, VMF_PATH)
    shutil.copy2(temp_bsp, BSP_PATH)
    shutil.copy2(temp_bsp, GAME_PATH)
    result = {
        "round": "R98g",
        "map": NAME,
        "backup": str(backup),
        "lights": len(keep),
        "brightness": 8,
        "origins": [e["origin"] for e in keep],
        "size": temp_bsp.stat().st_size,
        "sha256": sha(temp_bsp.read_bytes()),
        "game_sha256": sha(GAME_PATH.read_bytes()),
        "key_lumps_unchanged": True,
    }
    (ROOT / "reports" / "r98g_skyscraper_c3_lampalign.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
