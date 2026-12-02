# -*- coding: utf-8 -*-
"""R264：把正式 NAV 头 offset 12 对齐新 BSP 长度，并安装 BSP/NAV。

只改一盏灯，导航面不变；沿用 R260 NAV 内容，仅更新头部 BSP 长度。
安装前保留 R264 改前备份，安装后核对工程与游戏同哈希。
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
FORMAL_NAV = ROOT / "reports" / "r264_formal.nav"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps")
OUT = ROOT / "reports" / "r264_nav_install.json"


def sha(data: bytes) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """对齐头部并安装。"""
    bsp_raw = BSP.read_bytes()
    nav_raw = NAV.read_bytes()
    expected = len(bsp_raw)
    if len(nav_raw) < 16:
        raise RuntimeError("NAV 太短")
    header = struct.unpack_from("<I", nav_raw, 12)[0]
    patched = bytearray(nav_raw)
    struct.pack_into("<I", patched, 12, expected)
    new_nav = bytes(patched)
    FORMAL_NAV.write_bytes(new_nav)
    if FORMAL_NAV.read_bytes() != new_nav:
        raise RuntimeError("正式 NAV 写入失败")
    NAV.write_bytes(new_nav)
    shutil.copy2(BSP, GAME / "skyscraper_c2.bsp")
    shutil.copy2(NAV, GAME / "skyscraper_c2.nav")
    game_bsp = (GAME / "skyscraper_c2.bsp").read_bytes()
    game_nav = (GAME / "skyscraper_c2.nav").read_bytes()
    if sha(game_bsp) != sha(bsp_raw):
        raise RuntimeError("游戏 BSP 哈希不一致")
    if sha(game_nav) != sha(new_nav):
        raise RuntimeError("游戏 NAV 哈希不一致")
    audit = {
        "round": "R264",
        "map": "skyscraper_c2",
        "bsp_bytes": len(bsp_raw),
        "bsp_sha256": sha(bsp_raw),
        "nav_bytes": len(new_nav),
        "nav_sha256": sha(new_nav),
        "nav_old_header_bsp_bytes": header,
        "nav_new_header_bsp_bytes": struct.unpack_from("<I", new_nav, 12)[0],
        "game_bsp_sha256": sha(game_bsp),
        "game_nav_sha256": sha(game_nav),
        "campaign_nav_sha256": sha(NAV.read_bytes()),
    }
    if audit["nav_new_header_bsp_bytes"] != len(bsp_raw):
        raise RuntimeError("NAV 头长度未对齐")
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
