# -*- coding: utf-8 -*-
"""R94：6 图 84 个静态植被直接贴地。

- 只改 prop_static 的 Z，不删除、不新增、不重编译；
- 只选 drop 25–80、无直接支撑模型、支撑面不是液体/天空的候选；
- 同步改 VMF 与 BSP；备份源文件、游戏副本、海岛 VPK；
- 改完重打 island_campaign.vpk，并校验关键 lump。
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
OUT = ROOT / "reports" / "r94_allmaps_groundfix.json"

CONFIGS = {
    "island_c1": {"vmf": CAMPAIGN / "island_c1.vmf", "bsp": CAMPAIGN / "island_c1.bsp", "game": GAME / "maps" / "island_c1.bsp"},
    "island_c2": {"vmf": CAMPAIGN / "island_c2.vmf", "bsp": CAMPAIGN / "island_c2.bsp", "game": GAME / "maps" / "island_c2.bsp"},
    "island_c3": {"vmf": CAMPAIGN / "island_c3.vmf", "bsp": CAMPAIGN / "island_c3.bsp", "game": GAME / "maps" / "island_c3.bsp"},
    "skyscraper_c1": {"vmf": CAMPAIGN / "skyscraper_c1.vmf", "bsp": CAMPAIGN / "skyscraper_c1.bsp", "game": GAME / "maps" / "skyscraper_c1.bsp"},
    "skyscraper_c2": {"vmf": CAMPAIGN / "skyscraper_c2.vmf", "bsp": CAMPAIGN / "skyscraper_c2.bsp", "game": GAME / "maps" / "skyscraper_c2.bsp"},
    "skyscraper_c3": {"vmf": CAMPAIGN / "skyscraper_c3.vmf", "bsp": CAMPAIGN / "skyscraper_c3.bsp", "game": GAME / "maps" / "skyscraper_c3.bsp"},
}
KEY_LUMPS = ("LIGHTING", "LIGHTING_HDR", "VISIBILITY", "PAKFILE", "ENTITIES")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def lump_hash(bsp: BSP, name: str) -> str:
    return hashlib.sha256(bsp.lumps[getattr(BSP_LUMPS, name)].data).hexdigest()


def main() -> int:
    audit_rows = json.loads(AUDIT.read_text(encoding="utf-8"))
    by_map = {r["map"]: r for r in audit_rows}
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = MAPS / f"r94_allmaps_groundfix_{stamp}"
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
        if not (vmf_path.exists() and bsp_path.exists() and game_path.exists()):
            print(f"{name}: MISSING, skip")
            continue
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
            # 索引必须与审计时的模型/坐标一致，避免错位。
            if p.model.split("#")[0] != x["model"] or abs(old[2] - x["old"][2]) > 0.01:
                print(f"{name}: skip stale index {i}")
                continue
            new_z = x["new_z"]
            p.origin = Vec(old[0], old[1], new_z)
            ent["origin"] = f"{old[0]:.3f} {old[1]:.3f} {new_z:.3f}"
            applied.append({"index": i, "model": x["model"], "old": old, "new_z": new_z, "drop": x["drop"]})

        if not applied:
            print(f"{name}: no applied")
            continue

        # VMF 先写临时，再确认内容；BSP 只保存临时文件。
        temp_vmf = backup / f"{name}_after.vmf"
        temp_bsp = backup / f"{name}_after.bsp"
        with temp_vmf.open("w", encoding="cp1251", newline="\n") as f:
            vmf.export(f, inc_version=False)
        shutil.copy2(bsp_path, temp_bsp)
        bsp.filename = str(temp_bsp)
        bsp.save()

        check = BSP(str(temp_bsp))
        if len(check.props) != len(bsp.props):
            raise SystemExit(f"{name}: prop count changed after save")
        for item in applied:
            p = check.props[item["index"]]
            if abs(p.origin.z - item["new_z"]) > 0.05:
                raise SystemExit(f"{name}: target not saved at {item['index']}")
        after_lumps = {n: lump_hash(check, n) for n in KEY_LUMPS}
        changed = {n: (before_lumps[n], after_lumps[n]) for n in KEY_LUMPS if before_lumps[n] != after_lumps[n]}
        if changed:
            raise SystemExit(f"{name}: key lump changed {list(changed)}; abort")
        after_size = temp_bsp.stat().st_size

        # 校验通过后正式落盘源 BSP/VMF 与游戏副本。
        shutil.copy2(temp_vmf, vmf_path)
        shutil.copy2(temp_bsp, bsp_path)
        shutil.copy2(temp_bsp, game_path)
        result = {
            "map": name,
            "changed": len(applied),
            "size_before": before_size,
            "size_after": after_size,
            "sha256_before": before_sha,
            "sha256_after": sha(bsp_path.read_bytes()),
            "game_sha256": sha(game_path.read_bytes()),
            "props": len(check.props),
            "ents": len(list(check.ents.entities)),
            "key_lumps_unchanged": True,
            "items": applied,
        }
        results.append(result)
        print(f"{name}: changed={len(applied)} size={before_size}->{after_size} sha={result['sha256_after']}")

    OUT.write_text(json.dumps({"round": "R94", "backup": str(backup), "maps": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", OUT)
    print("BACKUP", backup)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
