# -*- coding: utf-8 -*-
"""R96：island_c3 三个平地低差悬空物贴地。

只选 R92 审计中 gap 8–25、周围五个采样点地面高差 <=2 的：
- i=19 firehydrant
- i=20 newspaper_dispensers
- i=22 planter001_192
斜坡候选不动；改完重打 island_campaign.vpk。
"""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

from srctools import VMF, Vec
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
NAME = "island_c3"
VMF_PATH = CAMPAIGN / f"{NAME}.vmf"
BSP_PATH = CAMPAIGN / f"{NAME}.bsp"
GAME_PATH = GAME / "maps" / f"{NAME}.bsp"
AUDIT = ROOT / "reports" / "r92_island_c3_prop_audit.json"
OUT = ROOT / "reports" / "r96_island_c3_lowfix.json"
TARGET_INDICES = (19, 20, 22)
KEY_LUMPS = ("LEAFS", "FACES", "LIGHTING", "LIGHTING_HDR", "VISIBILITY", "PAKFILE", "ENTITIES")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    rows = json.loads(AUDIT.read_text(encoding="utf-8"))
    by_i = {r["i"]: r for r in rows}
    targets = [by_i[i] for i in TARGET_INDICES]
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "maps" / f"r96_island_c3_lowfix_{stamp}"
    backup.mkdir(parents=True)
    for src in (VMF_PATH, BSP_PATH, GAME_PATH):
        shutil.copy2(src, backup / f"{NAME}_{src.name}")

    vmf = VMF.parse(VMF_PATH)
    static_ents = [e for e in vmf.entities if e["classname"] == "prop_static"]
    bsp = BSP(str(BSP_PATH))
    if len(static_ents) != len(bsp.props):
        raise SystemExit(f"prop 数不一致 {len(static_ents)} vs {len(bsp.props)}")
    before_keys = {k: sha(bsp.lumps[getattr(BSP_LUMPS, k)].data) for k in KEY_LUMPS}

    applied = []
    for r in targets:
        i = r["i"]
        x, y, z = r["origin"]
        floor_z = float(r["floor"][0])
        new_z = floor_z + 0.5
        p = bsp.props[i]
        ent = static_ents[i]
        old = [float(v) for v in ent["origin"].split()[:3]]
        if p.model.split("#")[0] != r["model"] or abs(old[2] - z) > 0.1:
            raise SystemExit(f"{i} 源数据不符 {p.model} {old} vs {r['model']} {r['origin']}")
        if abs(old[2] - new_z) < 5:
            continue
        p.origin = Vec(old[0], old[1], new_z)
        ent["origin"] = f"{old[0]:.3f} {old[1]:.3f} {new_z:.3f}"
        applied.append({"index": i, "model": r["model"], "old": old, "new_z": new_z,
                        "gap": r["gap"], "floor_z": floor_z})

    temp_vmf = backup / f"{NAME}_after.vmf"
    temp_bsp = backup / f"{NAME}_after.bsp"
    with temp_vmf.open("w", encoding="cp1251", newline="\n") as f:
        vmf.export(f, inc_version=False)
    shutil.copy2(BSP_PATH, temp_bsp)
    bsp.filename = str(temp_bsp)
    bsp.save()

    check = BSP(str(temp_bsp))
    for item in applied:
        if abs(check.props[item["index"]].origin.z - item["new_z"]) > 0.05:
            raise SystemExit(f"复验 {item['index']} 未生效")
    after_keys = {k: sha(check.lumps[getattr(BSP_LUMPS, k)].data) for k in KEY_LUMPS}
    changed = [k for k in KEY_LUMPS if before_keys[k] != after_keys[k]]
    if changed:
        raise SystemExit(f"关键 lump 变了 {changed}")

    shutil.copy2(temp_vmf, VMF_PATH)
    shutil.copy2(temp_bsp, BSP_PATH)
    shutil.copy2(temp_bsp, GAME_PATH)
    result = {
        "round": "R96",
        "map": NAME,
        "backup": str(backup),
        "changed": len(applied),
        "size_before": BSP_PATH.stat().st_size,
        "size_after": temp_bsp.stat().st_size,
        "sha256_after": sha(temp_bsp.read_bytes()),
        "game_sha256": sha(GAME_PATH.read_bytes()),
        "key_lumps_unchanged": True,
        "items": applied,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="items"}, ensure_ascii=False, indent=2))
    print("ITEMS", applied)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
