# -*- coding: utf-8 -*-
"""R94b：补修剩下 3 个非特殊格式的明确悬空植被。

- metro_c1 1 个 mall_bush01；
- metro_c3 1 个 mall_fern01（6 个 994/785 是上层平台假阳性，排除）；
- wheat_c3 1 个 swamp_rock01_grass；
- 只改 Z、同步 VMF/BSP/游戏副本；wheat 战役包随后重打。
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
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
AUDIT = ROOT / "reports" / "r94_allmaps_ground_audit.json"
OUT = ROOT / "reports" / "r94b_remaining_groundfix.json"

CONFIGS = {
    "metro_c1": {"vmf": CAMPAIGN / "metro_c1.vmf", "bsp": CAMPAIGN / "metro_c1.bsp", "game": GAME / "maps" / "metro_c1.bsp"},
    "metro_c3": {"vmf": CAMPAIGN / "metro_c3.vmf", "bsp": CAMPAIGN / "metro_c3.bsp", "game": GAME / "maps" / "metro_c3.bsp"},
    "wheat_c3": {"vmf": CAMPAIGN / "wheat_c3.vmf", "bsp": CAMPAIGN / "wheat_c3.bsp", "game": GAME / "maps" / "wheat_c3.bsp"},
}
KEY_LUMPS = ("LIGHTING", "LIGHTING_HDR", "VISIBILITY", "PAKFILE", "ENTITIES")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def lump_hash(bsp: BSP, name: str) -> str:
    return hashlib.sha256(bsp.lumps[getattr(BSP_LUMPS, name)].data).hexdigest()


def main() -> int:
    by_map = {r["map"]: r for r in json.loads(AUDIT.read_text(encoding="utf-8"))}
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = MAPS / f"r94b_remaining_groundfix_{stamp}"
    backup.mkdir(parents=True)
    results = []

    for name, cfg in CONFIGS.items():
        row = by_map.get(name)
        if not row:
            continue
        selected = [
            x for x in row.get("selected", [])
            if 25 <= x["drop"] <= 80
            and not x.get("support_model")
            and not any(k in str(x.get("support_mat", "")).lower() for k in
                        ("liquid", "water", "sky", "tools/", "trigger"))
        ]
        if not selected:
            continue
        vmf_path, bsp_path, game_path = cfg["vmf"], cfg["bsp"], cfg["game"]
        for src in (vmf_path, bsp_path, game_path):
            shutil.copy2(src, backup / f"{name}_{src.name}")
        before_size = bsp_path.stat().st_size
        before_sha = sha(bsp_path.read_bytes())

        vmf = VMF.parse(vmf_path)
        bsp = BSP(str(bsp_path))
        static_ents = [e for e in vmf.entities if e["classname"] == "prop_static"]
        if len(static_ents) != len(bsp.props):
            raise SystemExit(f"{name}: prop count mismatch {len(static_ents)} vs {len(bsp.props)}")
        before_lumps = {n: lump_hash(bsp, n) for n in KEY_LUMPS}

        applied = []
        for x in selected:
            i = x["index"]
            p = bsp.props[i]
            ent = static_ents[i]
            old = [float(v) for v in ent["origin"].split()[:3]]
            if p.model.split("#")[0] != x["model"] or abs(old[2] - x["old"][2]) > 0.01:
                print(f"{name}: skip stale index {i}")
                continue
            new_z = x["new_z"]
            p.origin = Vec(old[0], old[1], new_z)
            ent["origin"] = f"{old[0]:.3f} {old[1]:.3f} {new_z:.3f}"
            applied.append({"index": i, "model": x["model"], "old": old, "new_z": new_z, "drop": x["drop"]})

        if not applied:
            continue
        temp_vmf = backup / f"{name}_after.vmf"
        temp_bsp = backup / f"{name}_after.bsp"
        with temp_vmf.open("w", encoding="cp1251", newline="\n") as f:
            vmf.export(f, inc_version=False)
        shutil.copy2(bsp_path, temp_bsp)
        bsp.filename = str(temp_bsp)
        bsp.save()

        check = BSP(str(temp_bsp))
        for item in applied:
            if abs(check.props[item["index"]].origin.z - item["new_z"]) > 0.05:
                raise SystemExit(f"{name}: target not saved at {item['index']}")
        after_lumps = {n: lump_hash(check, n) for n in KEY_LUMPS}
        if any(before_lumps[n] != after_lumps[n] for n in KEY_LUMPS):
            raise SystemExit(f"{name}: key lump changed")

        shutil.copy2(temp_vmf, vmf_path)
        shutil.copy2(temp_bsp, bsp_path)
        shutil.copy2(temp_bsp, game_path)
        result = {
            "map": name,
            "changed": len(applied),
            "size_before": before_size,
            "size_after": temp_bsp.stat().st_size,
            "sha256_before": before_sha,
            "sha256_after": sha(bsp_path.read_bytes()),
            "game_sha256": sha(game_path.read_bytes()),
            "props": len(check.props),
            "ents": len(list(check.ents.entities)),
            "key_lumps_unchanged": True,
            "items": applied,
        }
        results.append(result)
        print(f"{name}: changed={len(applied)} size={result['size_before']}->{result['size_after']} sha={result['sha256_after']}")

    OUT.write_text(json.dumps({"round": "R94b", "backup": str(backup), "maps": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", OUT)
    print("BACKUP", backup)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
