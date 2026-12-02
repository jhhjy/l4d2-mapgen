# -*- coding: utf-8 -*-
"""第五批最终校验：11 图 BSP/PVS、8 图游戏副本、海岛 VPK 内外哈希、实体坐标。"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

from srctools.filesys import get_filesystem

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VPK = ROOT / "maps" / "island_campaign.vpk"
ADDON = GAME / "addons" / "island_campaign.vpk"
INSTALL = ROOT / "reports" / "all_maps_detail_round5_install_20261122.json"
CRATEFIX = ROOT / "reports" / "all_maps_detail_round5_cratefix_20261122.json"
OUT = ROOT / "reports" / "all_maps_detail_round5_verify_20261122.json"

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
CHANGED = ("metro_c1", "metro_c2", "metro_c3", "maze_alone", "island_c1", "island_c2", "island_c3", "wheat_c1")


def sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest().upper()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def lump(data: bytes, idx: int) -> bytes:
    off, length = struct.unpack_from("<ii", data, 12 + idx * 16)
    return data[off:off + length]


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
    cratefix = {row["map"]: row for row in json.loads(CRATEFIX.read_text(encoding="utf-8"))}
    maps = {}
    for name, path in MAPS.items():
        data = path.read_bytes()
        row = {
            "size": len(data),
            "sha1": sha1(data),
            "pvs_bytes": len(lump(data, 4)),
            "pvs_sha1": sha1(lump(data, 4)),
        }
        if name in CHANGED:
            game_path = GAME / "maps" / f"{name}.bsp"
            game_data = game_path.read_bytes()
            row.update({
                "game_size": len(game_data),
                "game_sha1": sha1(game_data),
                "game_same": sha1(data) == sha1(game_data),
                "pvs_same_as_install": sha1(lump(data, 4)) == install[name]["pvs_sha1_before"],
            })
        maps[name] = row

    ents = {}
    for name, targets in {
        "metro_c1": ("m1_detail_crate", "m1_detail_trash"),
        "metro_c2": ("m2_detail_crate", "m2_detail_trash"),
        "metro_c3": ("m3_detail_crate", "m3_detail_trash"),
        "island_c1": ("i1_detail_crate", "i1_detail_pallet"),
        "island_c2": ("i2_detail_pallet", "i2_detail_crate"),
        "island_c3": ("i3_detail_trash", "i3_detail_tire", "i3_detail_crate"),
        "maze_alone": ("maze_detail_pallet",),
        "wheat_c1": ("wheat_detail_hay", "wheat_detail_pallet"),
    }.items():
        data = MAPS[name].read_bytes()
        ents[name] = {target: entity_info(data, target) for target in targets}

    fs = get_filesystem(str(VPK))
    inner = {}
    for name in ("maps/island_c1.bsp", "maps/island_c2.bsp", "maps/island_c3.bsp"):
        with fs[name].open_bin() as f:
            data = f.read()
        inner[name] = {"size": len(data), "sha1": sha1(data)}

    out = {
        "generated_at": "2026-11-22T21:04:00+08:00",
        "maps": maps,
        "changed_maps": list(CHANGED),
        "all_changed_pvs_same": all(maps[n].get("pvs_same_as_install") for n in CHANGED),
        "all_changed_game_same": all(maps[n].get("game_same") for n in CHANGED),
        "total_bsp_size": sum(m["size"] for m in maps.values()),
        "total_pvs_bytes": sum(m["pvs_bytes"] for m in maps.values()),
        "cratefix": {
            "maps": list(cratefix),
            "all_pvs_same": all(row["pvs_same"] for row in cratefix.values()),
            "total_delta": sum(row["bsp_after"] - row["bsp_before"] for row in cratefix.values()),
        },
        "ents": ents,
        "all_crates_override": all(
            ents[name][target].get("classname") == "prop_dynamic_override"
            for name, target in {
                "metro_c1": "m1_detail_crate",
                "metro_c2": "m2_detail_crate",
                "metro_c3": "m3_detail_crate",
                "island_c1": "i1_detail_crate",
                "island_c2": "i2_detail_crate",
                "island_c3": "i3_detail_crate",
            }.items()
        ),
        "vpk": {
            "size": VPK.stat().st_size,
            "sha256": sha256(VPK),
            "addon_size": ADDON.stat().st_size,
            "addon_sha256": sha256(ADDON),
            "same": VPK.stat().st_size == ADDON.stat().st_size and sha256(VPK) == sha256(ADDON),
            "inner": inner,
        },
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("maps", "ents")}, ensure_ascii=False, indent=2))
    for name in CHANGED:
        m = maps[name]
        print(f"{name:15s} {m['size']:>10,} PVS {m['pvs_bytes']:>9,} same={m['pvs_same_as_install']} game={m['game_same']}")
    print(f"TOTAL {out['total_bsp_size']:,} PVS {out['total_pvs_bytes']:,}")
    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
