# -*- coding: utf-8 -*-
"""第九批终态校验：11 图 BSP/PVS、7 图游戏副本、非 ENTITIES lump、
海岛 VPK 内外哈希、7 个新增实体类名/模型、smoke。
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from datetime import datetime
from pathlib import Path

from srctools.filesys import get_filesystem

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VPK = ROOT / "maps" / "island_campaign.vpk"
ADDON = GAME / "addons" / "island_campaign.vpk"
PACK_VPK = ROOT / "maps" / "_pack_island" / "..vpk"
INSTALL = ROOT / "reports" / "all_maps_detail_round9_final_install_20261123.json"
OUT = ROOT / "reports" / "all_maps_detail_round9_verify_20261123.json"
BACKUP = ROOT / "maps" / "_all_details_round9_backup_20261122"
SMOKE = ROOT / "reports" / "walk_run" / "smoke_round9_final_20261123.log"

MAPS = {
    "skyscraper_c1": ROOT / "maps" / "campaign" / "skyscraper_c1.bsp",
    "skyscraper_c2": ROOT / "maps" / "campaign" / "skyscraper_c2.bsp",
    "skyscraper_c3": ROOT / "maps" / "campaign" / "skyscraper_c3.bsp",
    "metro_c1": ROOT / "maps" / "campaign" / "metro_c1.bsp",
    "metro_c2": ROOT / "maps" / "campaign" / "metro_c2.bsp",
    "metro_c3": ROOT / "maps" / "campaign" / "metro_c3.bsp",
    "maze_alone": ROOT / "maps" / "maze_alone.bsp",
    "island_c1": ROOT / "maps" / "campaign" / "island_c1.bsp",
    "island_c2": ROOT / "maps" / "campaign" / "island_c2.bsp",
    "island_c3": ROOT / "maps" / "campaign" / "island_c3.bsp",
    "wheat_c1": ROOT / "maps" / "campaign" / "wheat_c1.bsp",
}
CHANGED = (
    "skyscraper_c1",
    "skyscraper_c2",
    "skyscraper_c3",
    "island_c1",
    "island_c2",
    "island_c3",
    "wheat_c1",
)
NEW_ENTS = {
    "skyscraper_c1": ("c1_detail_picnic_table",),
    "skyscraper_c2": ("c2_detail_broken_sign",),
    "skyscraper_c3": ("c3_detail_picnic_table",),
    "island_c1": ("i1_detail_picnic",),
    "island_c2": ("i2_detail_icechest",),
    "island_c3": ("i3_detail_icechest",),
    "wheat_c1": ("wheat_detail_picnic",),
}


def sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest().upper()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def lump(data: bytes, idx: int) -> bytes:
    off, length = struct.unpack_from("<ii", data, 12 + idx * 16)
    return data[off:off + length]


def lump_count(data: bytes) -> int:
    return struct.unpack_from("<i", data, 4)[0]


def entity_info(data: bytes, target: str) -> dict:
    text = lump(data, 0).decode("latin-1", "replace")
    marker = f'"targetname" "{target}"'
    pos = text.find(marker)
    if pos < 0:
        return {"missing": True}
    start = text.rfind("{", 0, pos)
    end = text.find("}", pos)
    block = text[start:end + 1]
    return {
        "classname": re.search(r'"classname"\s+"([^"]*)"', block).group(1),
        "origin": re.search(r'"origin"\s+"([^"]*)"', block).group(1),
        "model": re.search(r'"model"\s+"([^"]*)"', block).group(1),
    }


def main() -> int:
    install = {row["map"]: row for row in json.loads(INSTALL.read_text(encoding="utf-8"))}
    maps = {}
    before_total = 0
    for name, path in MAPS.items():
        data = path.read_bytes()
        row = {
            "size": len(data),
            "sha1": sha1(data),
            "pvs_bytes": len(lump(data, 4)),
            "pvs_sha1": sha1(lump(data, 4)),
        }
        game_data = (GAME / "maps" / f"{name}.bsp").read_bytes()
        old_path = BACKUP / f"game_{name}.before-round9.bsp"
        if old_path.exists():
            old_data = old_path.read_bytes()
            before_total += len(old_data)
        else:
            # maze 第八批没动，直接把它自己作为“未改前”基准。
            old_data = data
            before_total += len(data)
        same_lumps = []
        for idx in range(1, lump_count(data)):
            if idx == 4:
                same_lumps.append(sha1(lump(old_data, idx)) == sha1(lump(data, idx)))
            else:
                same_lumps.append(
                    (struct.unpack_from("<ii", old_data, 12 + idx * 16) == struct.unpack_from("<ii", data, 12 + idx * 16))
                    and sha1(lump(old_data, idx)) == sha1(lump(data, idx))
                )
        row.update(
            {
                "game_size": len(game_data),
                "game_sha1": sha1(game_data),
                "game_same": sha1(data) == sha1(game_data),
                "pvs_same_as_before": sha1(lump(old_data, 4)) == sha1(lump(data, 4)),
                "non_entity_lumps_same": all(same_lumps),
                "install_bsp_after": install[name]["bsp_after"] if name in install else None,
            }
        )
        maps[name] = row

    ents = {}
    for name, targets in NEW_ENTS.items():
        data = MAPS[name].read_bytes()
        ents[name] = {target: entity_info(data, target) for target in targets}

    fs = get_filesystem(str(VPK))
    inner = {}
    for name in ("maps/island_c1.bsp", "maps/island_c2.bsp", "maps/island_c3.bsp"):
        with fs[name].open_bin() as f:
            data = f.read()
        inner[name] = {"size": len(data), "sha1": sha1(data)}

    smoke_passed = smoke_failed = 0
    if SMOKE.exists():
        smoke_text = SMOKE.read_text(encoding="utf-8")
        smoke_passed = smoke_text.count("| PASS |")
        smoke_failed = smoke_text.count("| FAIL |")

    out = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "maps": maps,
        "changed_maps": list(CHANGED),
        "all_changed_pvs_same": all(maps[n].get("pvs_same_as_before") for n in CHANGED),
        "all_changed_lumps_same": all(maps[n].get("non_entity_lumps_same") for n in CHANGED),
        "all_changed_game_same": all(maps[n].get("game_same") for n in CHANGED),
        "all_new_ents_override": all(
            ents[name][target].get("classname") == "prop_dynamic_override"
            for name, targets in NEW_ENTS.items()
            for target in targets
        ),
        "all_new_ents_present": all(
            not ents[name][target].get("missing")
            for name, targets in NEW_ENTS.items()
            for target in targets
        ),
        "new_ent_models": {
            name: {target: ents[name][target].get("model") for target in targets}
            for name, targets in NEW_ENTS.items()
        },
        "total_bsp_size_before": before_total,
        "total_bsp_size": sum(m["size"] for m in maps.values()),
        "total_bsp_delta": sum(m["size"] for m in maps.values()) - before_total,
        "total_bsp_delta_percent": round(
            (sum(m["size"] for m in maps.values()) - before_total) / before_total * 100, 4
        ),
        "total_pvs_bytes": sum(m["pvs_bytes"] for m in maps.values()),
        "smoke": {
            "passed": smoke_passed,
            "failed": smoke_failed,
            "log": "reports/walk_run/smoke_round9_final_20261123.log" if SMOKE.exists() else None,
        },
        "ents": ents,
        "vpk": {
            "size": VPK.stat().st_size,
            "sha256": sha256(VPK),
            "addon_size": ADDON.stat().st_size,
            "addon_sha256": sha256(ADDON),
            "same": VPK.stat().st_size == ADDON.stat().st_size and sha256(VPK) == sha256(ADDON),
            "pack_size": PACK_VPK.stat().st_size,
            "pack_same": VPK.stat().st_size == PACK_VPK.stat().st_size and sha256(VPK) == sha256(PACK_VPK),
            "inner": inner,
        },
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("maps", "ents")}, ensure_ascii=False, indent=2))
    for name in CHANGED:
        m = maps[name]
        print(
            f"{name:15s} {m['size']:>10,} PVS {m['pvs_bytes']:>9,} "
            f"pvs={m['pvs_same_as_before']} lumps={m['non_entity_lumps_same']} game={m['game_same']}"
        )
    print(f"TOTAL {out['total_bsp_size']:,} delta {out['total_bsp_delta']:,} PVS {out['total_pvs_bytes']:,}")
    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

