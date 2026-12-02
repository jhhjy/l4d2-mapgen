# -*- coding: utf-8 -*-
"""R237：核对 c3 VPK 相对 R236 终包只变 maps/island_c3.bsp。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PACK = ROOT / "maps" / "island_campaign.vpk"
PRE = Path(r"D:\L4D2_Work\r237_island_c3_sea_20261201-021630\island_campaign_pre.vpk")
BSP = ROOT / "maps" / "campaign" / "island_c3.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = ROOT / "reports" / "r237_island_c3_vpk_audit.json"


def sha(path: Path) -> str:
    """SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """前 16 位内容摘要。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main() -> None:
    """审计并写 JSON。"""
    old = VPK(str(PRE))
    new = VPK(str(PACK))
    old_names = sorted(old.filenames())
    new_names = sorted(new.filenames())
    if old_names != new_names:
        raise SystemExit("条目列表变化")
    old_digest = {n: digest(old[n].read()) for n in old_names}
    changed = [n for n in old_names if digest(new[n].read()) != old_digest[n]]
    if changed != ["maps/island_c3.bsp"]:
        raise SystemExit(f"变化条目异常 {changed}")
    if new["maps/island_c3.bsp"].read() != BSP.read_bytes():
        raise SystemExit("包内 c3 BSP 不一致")
    result = {
        "round": "R237",
        "map": "island_c3",
        "pack": {
            "entries": len(new_names),
            "bytes_before": PRE.stat().st_size,
            "bytes_after": PACK.stat().st_size,
            "sha_before": sha(PRE),
            "sha_after": sha(PACK),
            "changed_vs_pre": changed,
        },
        "bsp": {"bytes": BSP.stat().st_size, "sha256": sha(BSP)},
        "game_pack_sha256": sha(GAME / "addons" / "island_campaign.vpk"),
        "game_bsp_sha256": sha(GAME / "maps" / "island_c3.bsp"),
        "all_expected": changed == ["maps/island_c3.bsp"],
        "all_game_match": sha(GAME / "addons" / "island_campaign.vpk") == sha(PACK),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
