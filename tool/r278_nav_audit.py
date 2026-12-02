# -*- coding: utf-8 -*-
"""R278：metro_c1 NAV 头审计与工程侧补齐（默认只读，--apply 才复制）。

只做两件事：
1. 按原始 uint32 解析游戏侧 metro_c1.nav 的头，核对 magic/version 与 bsp_size；
2. 工程 maps/campaign 缺 NAV 时，把游戏侧 NAV 字节级复制过去（不改任何字节）。
不重新生成 NAV，不动机器人导航数据。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PROJECT_BSP = ROOT / "maps" / "campaign" / "metro_c1.bsp"
PROJECT_NAV = ROOT / "maps" / "campaign" / "metro_c1.nav"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\metro_c1.bsp")
GAME_NAV = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\metro_c1.nav")
OUT = ROOT / "reports" / "r278_metro_c1_nav_audit.json"


def sha256(path: Path) -> str:
    """返回大写 SHA256，和既有审计口径一致。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def header(raw: bytes) -> dict:
    """按 8 个 uint32 打印头，避免字段语义猜测。"""
    words = struct.unpack_from("<8I", raw, 0)
    return {
        "u32": [f"0x{w:08X}" for w in words],
        "magic_ok": words[0] == 0xFEEDFACE,
        "u32_04": words[1],
        "u32_08": words[2],
        "u32_12_bsp_size": words[3],
        "u32_16": words[4],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="缺工程 NAV 时从游戏侧复制")
    args = parser.parse_args()

    for p in (PROJECT_BSP, GAME_BSP, GAME_NAV):
        assert p.exists(), f"缺少前置文件：{p}"

    project_bsp_size = PROJECT_BSP.stat().st_size
    game_bsp_size = GAME_BSP.stat().st_size
    same_bsp = (
        project_bsp_size == game_bsp_size and sha256(PROJECT_BSP) == sha256(GAME_BSP)
    )

    nav_raw = GAME_NAV.read_bytes()
    nav_head = header(nav_raw)
    result = {
        "round": "R278",
        "map": "metro_c1",
        "apply": bool(args.apply),
        "project_bsp": {
            "path": str(PROJECT_BSP),
            "bytes": project_bsp_size,
            "sha256": sha256(PROJECT_BSP),
        },
        "game_bsp": {
            "path": str(GAME_BSP),
            "bytes": game_bsp_size,
            "sha256": sha256(GAME_BSP),
        },
        "project_game_bsp_same": same_bsp,
        "game_nav": {
            "path": str(GAME_NAV),
            "bytes": len(nav_raw),
            "sha256": hashlib.sha256(nav_raw).hexdigest().upper(),
            **nav_head,
        },
        "header_matches_bsp": nav_head["u32_12_bsp_size"] == game_bsp_size,
        "project_nav_exists_before": PROJECT_NAV.exists(),
    }

    if args.apply:
        assert result["header_matches_bsp"], "NAV 头 bsp_size 与 BSP 不一致，拒绝复制"
        if not PROJECT_NAV.exists():
            # 字节级复制，不改内容；先写临时文件再替换。
            tmp = PROJECT_NAV.with_suffix(".nav.r278tmp")
            shutil.copyfile(GAME_NAV, tmp)
            tmp.replace(PROJECT_NAV)
        result["project_nav_after"] = {
            "path": str(PROJECT_NAV),
            "bytes": PROJECT_NAV.stat().st_size,
            "sha256": sha256(PROJECT_NAV),
            **header(PROJECT_NAV.read_bytes()),
        }
        result["project_game_nav_same"] = sha256(PROJECT_NAV) == sha256(GAME_NAV)
    else:
        result["project_game_nav_same"] = None

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
