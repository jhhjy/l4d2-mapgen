# -*- coding: utf-8 -*-
"""R271：同步 skyscraper_c1 NAV 头中的 BSP 尺寸。

背景：NAV v16 头里的 bsp_size 仍是旧值 25,638,724，而当前正式 BSP 是
20,444,545。这里只改偏移 12 的 4 字节，保留全部导航区域和连接数据。
默认只审计；加 --apply 才写回工程与游戏目录。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PROJECT_BSP = ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"
PROJECT_NAV = ROOT / "maps" / "campaign" / "skyscraper_c1.nav"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\skyscraper_c1.bsp")
GAME_NAV = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\skyscraper_c1.nav")
OUT = ROOT / "reports" / "r271_skyscraper_c1_nav_sync.json"


def sha256(path: Path) -> str:
    """返回大写 SHA256，便于与既有审计口径对齐。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def parse_header(data: bytes) -> dict:
    """解析 NAV v16 头：magic + version + subversion + reserved + bsp_size。"""
    magic, version, subversion, reserved, bsp_size = struct.unpack_from("<IHHII", data, 0)
    return {
        "magic": f"0x{magic:08X}",
        "version": version,
        "subversion": subversion,
        "reserved": reserved,
        "header_bsp_size": bsp_size,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="真正写回 NAV；缺省只审计")
    args = parser.parse_args()

    assert PROJECT_BSP.exists(), PROJECT_BSP
    assert GAME_BSP.exists(), GAME_BSP
    assert GAME_NAV.exists(), GAME_NAV

    project_bsp_size = PROJECT_BSP.stat().st_size
    game_bsp_size = GAME_BSP.stat().st_size
    assert project_bsp_size == game_bsp_size, (project_bsp_size, game_bsp_size)
    assert sha256(PROJECT_BSP) == sha256(GAME_BSP), "工程与游戏 BSP 不同哈希"

    source_nav = PROJECT_NAV if PROJECT_NAV.exists() else GAME_NAV
    data = bytearray(source_nav.read_bytes())
    before = parse_header(data)
    assert before["magic"] == "0xFEEDFACE", before
    assert before["version"] == 16 and before["subversion"] == 0, before

    result = {
        "round": "R271",
        "map": "skyscraper_c1",
        "apply": bool(args.apply),
        "source_nav": str(source_nav),
        "project_nav_exists_before": PROJECT_NAV.exists(),
        "bsp": {
            "project_path": str(PROJECT_BSP),
            "game_path": str(GAME_BSP),
            "bytes": project_bsp_size,
            "sha256": sha256(PROJECT_BSP),
        },
        "nav_before": {
            "path": str(source_nav),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest().upper(),
            **before,
        },
    }

    if before["header_bsp_size"] != project_bsp_size:
        # 只动 bsp_size 字段；导航区域、连接、ladder 等数据保持字节级原样。
        struct.pack_into("<I", data, 12, project_bsp_size)
        result["nav_after_expected"] = {
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest().upper(),
            **parse_header(data),
        }
        if args.apply:
            # 先写临时文件再替换，避免写一半留下坏 NAV。
            for target in (PROJECT_NAV, GAME_NAV):
                tmp = target.with_suffix(target.suffix + ".r271tmp")
                tmp.write_bytes(data)
                os.replace(tmp, target)
            result["written"] = {
                "project_nav": {
                    "path": str(PROJECT_NAV),
                    "bytes": PROJECT_NAV.stat().st_size,
                    "sha256": sha256(PROJECT_NAV),
                    **parse_header(PROJECT_NAV.read_bytes()),
                },
                "game_nav": {
                    "path": str(GAME_NAV),
                    "bytes": GAME_NAV.stat().st_size,
                    "sha256": sha256(GAME_NAV),
                    **parse_header(GAME_NAV.read_bytes()),
                },
            }
    else:
        result["nav_after_expected"] = result["nav_before"]

    result["header_match_after_expected"] = (
        result["nav_after_expected"]["header_bsp_size"] == project_bsp_size
    )
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
