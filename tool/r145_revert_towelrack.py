# -*- coding: utf-8 -*-
"""R145：把毛巾架从西墙内部退回墙面外 1.26 单位。

VMF 西墙刷 9909 的实际内表面是 x=-2502.26，不是 -2518.26；
原坐标 -2501.00 才是贴墙且能看见的，-2517.00 已进入墙体导致实拍消失。
本脚本只还原 origin 字符串，长度不变。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c2.bsp"
VMF = ROOT / "maps" / "campaign" / "island_c2.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c2.bsp")
OUT = ROOT / "reports" / "r145_island_c2_towelrack_revert.json"

OLD = b'"origin" "-2517.00 -2385.00 1242.00"'
NEW = b'"origin" "-2501.00 -2385.00 1242.00"'


def sha(data: bytes) -> str:
    """字节 SHA256，统一大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> None:
    """还原可视位置并记录。"""
    raw = BSP.read_bytes()
    if raw.count(OLD) != 1:
        raise SystemExit(f"BSP origin 命中数异常: {raw.count(OLD)}")
    fixed = raw.replace(OLD, NEW, 1)
    if len(fixed) != len(raw):
        raise SystemExit("BSP 长度变化，不能原地替换")
    BSP.write_bytes(fixed)
    GAME_BSP.write_bytes(fixed)

    vmf = VMF.read_bytes()
    if vmf.count(OLD) != 1:
        raise SystemExit(f"VMF origin 命中数异常: {vmf.count(OLD)}")
    VMF.write_bytes(vmf.replace(OLD, NEW, 1))

    audit = {
        "round": "R145",
        "map": "island_c2",
        "change": "revert towel rack to visible wall offset",
        "origin_before": [-2517.0, -2385.0, 1242.0],
        "origin_after": [-2501.0, -2385.0, 1242.0],
        "west_wall_inner_x": -2502.26,
        "bsp_bytes": BSP.stat().st_size,
        "bsp_sha_before": sha(raw),
        "bsp_sha_after": sha(fixed),
        "vmf_bytes": VMF.stat().st_size,
        "status": "reverted_pending_repack",
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
