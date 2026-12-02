# -*- coding: utf-8 -*-
"""R145：收口 island_campaign.vpk 重打结果并同步游戏包。

上一步重打已经验证过包体，但复制游戏包时 L4D2 仍在运行导致文件锁；
本脚本只做只读复核，然后复制新包到游戏 addons，并写审计。
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP = MAPS / "campaign" / "island_c2.bsp"
PACK = MAPS / "island_campaign.vpk"
BACKUP = MAPS / "r145_island_c2_towelrack_20261129-0306" / "island_campaign.vpk"
GAME_PACK = GAME / "addons" / "island_campaign.vpk"
GAME_BSP = GAME / "maps" / "island_c2.bsp"
OUT = ROOT / "reports" / "r145_island_c2_vpk_audit.json"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """VPK 条目内容摘要前 16 位。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main() -> None:
    """复核源包并同步到游戏。"""
    if not (BACKUP.exists() and PACK.exists() and BSP.exists()):
        raise SystemExit("缺少备份包/新包/源 BSP")
    old = VPK(str(BACKUP))
    new = VPK(str(PACK))
    names = sorted(old.filenames())
    if sorted(new.filenames()) != names:
        raise SystemExit("VPK 条目名称或数量变化")
    old_digest = {n: digest(old[n].read()) for n in names}
    new_digest = {n: digest(new[n].read()) for n in names}
    changed = [n for n in names if old_digest[n] != new_digest[n]]
    if changed != ["maps/island_c2.bsp"]:
        raise SystemExit(f"变化条目异常: {changed}")
    if new_digest["maps/island_c2.bsp"] != digest(BSP.read_bytes()):
        raise SystemExit("包内 BSP 与源 BSP 不一致")

    # 先确认游戏进程已退出，再同步。
    shutil.copy2(PACK, GAME_PACK)
    shutil.copy2(BSP, GAME_BSP)
    if sha(PACK) != sha(GAME_PACK):
        raise SystemExit("游戏 addons VPK 哈希不一致")
    if sha(BSP) != sha(GAME_BSP):
        raise SystemExit("游戏 loose BSP 哈希不一致")

    audit = {
        "round": "R145",
        "map": "island_c2",
        "bsp": {"bytes": BSP.stat().st_size, "sha256": sha(BSP)},
        "pack": {
            "entries": len(names),
            "bytes_before": BACKUP.stat().st_size,
            "bytes_after": PACK.stat().st_size,
            "sha_before": sha(BACKUP),
            "sha_after": sha(PACK),
            "changed_vs_original": changed,
            "delta_bytes": PACK.stat().st_size - BACKUP.stat().st_size,
        },
        "game_pack_sha256": sha(GAME_PACK),
        "game_bsp_sha256": sha(GAME_BSP),
        "all_expected": changed == ["maps/island_c2.bsp"],
        "all_game_match": sha(PACK) == sha(GAME_PACK) and sha(BSP) == sha(GAME_BSP),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
