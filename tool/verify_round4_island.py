# -*- coding: utf-8 -*-
"""第四批海岛 c2/c3 最终校验：VPK 内外 BSP、游戏副本、实体坐标和 PVS 哈希。"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from srctools.filesys import get_filesystem

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VPK = ROOT / "maps" / "island_campaign.vpk"
ADDON = GAME / "addons" / "island_campaign.vpk"
OUT = ROOT / "reports" / "island_round4_verify_20261122.json"


def sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest().upper()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def lump(data: bytes, idx: int) -> bytes:
    off, length = struct.unpack_from("<ii", data, 12 + idx * 16)
    return data[off:off + length]


def entity_info(data: bytes, target: str) -> dict:
    """从 BSP 活动 ENTITIES 里读目标实体的 origin 和 classname。"""
    text = lump(data, 0).decode("utf-8")
    marker = f'"targetname" "{target}"'
    pos = text.find(marker)
    start = text.rfind("{", 0, pos)
    end = text.find("}", pos)
    block = text[start:end + 1]
    import re
    return {
        "classname": re.search(r'"classname"\s+"([^"]*)"', block).group(1),
        "origin": re.search(r'"origin"\s+"([^"]*)"', block).group(1),
    }


def main() -> int:
    fs = get_filesystem(str(VPK))
    inner = {}
    for name in ("maps/island_c1.bsp", "maps/island_c2.bsp", "maps/island_c3.bsp"):
        with fs[name].open_bin() as f:
            data = f.read()
        inner[name] = {"size": len(data), "sha1": sha1(data)}

    maps = {}
    for name in ("island_c1", "island_c2", "island_c3"):
        ws_path = ROOT / "maps" / "campaign" / f"{name}.bsp"
        game_path = GAME / "maps" / f"{name}.bsp"
        ws_data = ws_path.read_bytes()
        game_data = game_path.read_bytes()
        maps[name] = {
            "workspace_size": len(ws_data),
            "workspace_sha1": sha1(ws_data),
            "game_size": len(game_data),
            "game_sha1": sha1(game_data),
            "same": sha1(ws_data) == sha1(game_data),
            "pvs_sha1": sha1(lump(ws_data, 4)),
        }

    ents = {
        "island_c2": {"i2_detail_pallet": entity_info((ROOT / "maps" / "campaign" / "island_c2.bsp").read_bytes(), "i2_detail_pallet")},
        "island_c3": {
            "i3_detail_trash": entity_info((ROOT / "maps" / "campaign" / "island_c3.bsp").read_bytes(), "i3_detail_trash"),
            "i3_detail_tire": entity_info((ROOT / "maps" / "campaign" / "island_c3.bsp").read_bytes(), "i3_detail_tire"),
        },
    }

    out = {
        "vpk_size": VPK.stat().st_size,
        "vpk_sha256": sha256(VPK),
        "addon_size": ADDON.stat().st_size,
        "addon_sha256": sha256(ADDON),
        "same_vpk": VPK.stat().st_size == ADDON.stat().st_size and sha256(VPK) == sha256(ADDON),
        "inner": inner,
        "maps": maps,
        "ents": ents,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
