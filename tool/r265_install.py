# -*- coding: utf-8 -*-
"""R265：安装正式 skyscraper_c2 BSP/NAV，并核对工程与游戏同哈希。

本轮 BSP 最终长度仍为 30,763,309 B，NAV 头部无需改动；
但必须核对 NAV offset 12 与新 BSP 长度一致。NAV 内容沿用 R260 已验收版本。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMP = ROOT / "maps" / "campaign"
BSP = CAMP / "skyscraper_c2.bsp"
NAV = CAMP / "skyscraper_c2.nav"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps")
OUT = ROOT / "reports" / "r265_install.json"


def sha(data: bytes) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """复制并核对。"""
    bsp_raw = BSP.read_bytes()
    nav_raw = NAV.read_bytes()
    header = struct.unpack_from("<I", nav_raw, 12)[0]
    if header != len(bsp_raw):
        raise RuntimeError(f"NAV 头 {header} != BSP {len(bsp_raw)}")
    shutil.copy2(BSP, GAME / "skyscraper_c2.bsp")
    shutil.copy2(NAV, GAME / "skyscraper_c2.nav")
    game_bsp = (GAME / "skyscraper_c2.bsp").read_bytes()
    game_nav = (GAME / "skyscraper_c2.nav").read_bytes()
    if sha(game_bsp) != sha(bsp_raw):
        raise RuntimeError("游戏 BSP 哈希不一致")
    if sha(game_nav) != sha(nav_raw):
        raise RuntimeError("游戏 NAV 哈希不一致")
    audit = {
        "round": "R265",
        "map": "skyscraper_c2",
        "bsp_bytes": len(bsp_raw),
        "bsp_sha256": sha(bsp_raw),
        "nav_bytes": len(nav_raw),
        "nav_sha256": sha(nav_raw),
        "nav_header_bsp_bytes": header,
        "game_bsp_sha256": sha(game_bsp),
        "game_nav_sha256": sha(game_nav),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
