# -*- coding: utf-8 -*-
"""R277：把旧 NAV 作为引导文件装回游戏，并把 header 的 BSP 长度改成当前 BSP。

背景：maze_c3 没有 NAV 时，玩家会被放到 trigger_changelevel（y4300..4333）
内部，加载即 changelevel credits，nav_generate 无从执行。
做法：复制备份旧 NAV → 把偏移 12 的 uint32 改成新 BSP 长度 → 写入游戏 maps，
让地图先以“可跑但待重算”的状态载入，再由 F10 的 nav_generate 覆盖。
不改正式 VMF/BSP；正式 NAV 暂不动。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
PROJ_BSP = ROOT / "maps" / "maze_c3.bsp"
OLD_NAV = Path(r"D:\L4D2_Work\R277_maze_c3_westdeck_ramp_20261202-131029\game_maps\maze_c3.nav.pre_f10.bak")
GAME_NAV = GAME / "left4dead2" / "maps" / "maze_c3.nav"
OUT = ROOT / "reports" / "r277_seed_nav.json"


def sha(p: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def main() -> int:
    bsp_size = PROJ_BSP.stat().st_size
    raw = bytearray(OLD_NAV.read_bytes())
    old_header = struct.unpack_from("<I", raw, 12)[0]
    struct.pack_into("<I", raw, 12, bsp_size)
    GAME_NAV.write_bytes(raw)
    new_header = struct.unpack_from("<I", GAME_NAV.read_bytes(), 12)[0]
    result = {
        "source_nav": str(OLD_NAV),
        "source_nav_bytes": len(raw),
        "source_nav_sha256": sha(OLD_NAV),
        "old_header_bsp_size": old_header,
        "new_header_bsp_size": new_header,
        "project_bsp_bytes": bsp_size,
        "header_matches": new_header == bsp_size,
        "installed_nav_bytes": GAME_NAV.stat().st_size,
        "installed_nav_sha256": sha(GAME_NAV),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
