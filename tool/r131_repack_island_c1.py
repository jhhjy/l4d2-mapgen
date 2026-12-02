# -*- coding: utf-8 -*-
"""R131：把注入撤离遗留物后的 island_c1.bsp 精确装入 island_campaign.vpk。"""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")

PACK = "island_campaign.vpk"
BSP = MAPS / "campaign" / "island_c1.bsp"
BACKUP = MAPS / "r131_island_c1_evac_backup_20261128-2245"
STAGE = MAPS / "_r131_stage_island_campaign"
OUT = ROOT / "reports" / "r131_island_c1_vpk_audit.json"
EXPECTED_CHANGED = {"maps/island_c1.bsp"}


def sha(path):
    """完整 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data):
    """短哈希，便于审计对照。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main():
    source = MAPS / PACK
    game_pack = GAME / "addons" / PACK
    game_bsp = GAME / "maps" / "island_c1.bsp"

    if not BSP.exists() or not source.exists() or not game_pack.exists():
        raise SystemExit("缺少 BSP 或 VPK")
    if not (BACKUP / PACK).exists():
        raise SystemExit("缺少原包备份")
    if sha(source) != sha(BACKUP / PACK) or sha(game_pack) != sha(BACKUP / PACK):
        raise SystemExit("源包/游戏包与备份不一致，停止")

    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    old_pack = VPK(source)
    old_names = sorted(old_pack.filenames())
    old_entries = {n: digest(old_pack[n].read()) for n in old_names}
    old_bsp = old_pack["maps/island_c1.bsp"].read()
    old_pack.extract_all(str(STAGE))
    print(f"解包 {len(old_names)} 条；旧 BSP {len(old_bsp)} B / {digest(old_bsp)}")

    shutil.copy2(BSP, STAGE / "maps" / "island_c1.bsp")
    subprocess.run([str(VPK_EXE), str(STAGE)], cwd=str(MAPS), check=True, capture_output=True, text=True)
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    if not packed.exists():
        raise SystemExit("找不到重打 VPK")

    new_pack = VPK(packed)
    new_names = sorted(new_pack.filenames())
    if new_names != old_names:
        raise RuntimeError(f"条目列表变化 {len(old_names)} -> {len(new_names)}")
    changed = [n for n in old_names if digest(new_pack[n].read()) != old_entries[n]]
    if set(changed) != EXPECTED_CHANGED:
        raise RuntimeError(f"变化条目异常 {changed}")
    if digest(new_pack["maps/island_c1.bsp"].read()) != digest(BSP.read_bytes()):
        raise RuntimeError("包内 BSP 哈希不一致")

    old_bytes = (BACKUP / PACK).stat().st_size
    new_sha = sha(packed)
    shutil.copy2(packed, source)
    shutil.copy2(packed, game_pack)
    shutil.copy2(BSP, game_bsp)
    if sha(source) != sha(game_pack):
        raise RuntimeError("源包/游戏包不同哈希")
    if sha(BSP) != sha(game_bsp):
        raise RuntimeError("BSP/游戏 loose 不同哈希")

    result = {
        "round": "R131",
        "map": "island_c1",
        "backup": str(BACKUP),
        "bsp": {"bytes": BSP.stat().st_size, "sha256": sha(BSP)},
        "game_loose": {"bytes": game_bsp.stat().st_size, "sha256": sha(game_bsp)},
        "pack": {
            "entries": len(new_names),
            "old_bytes": old_bytes,
            "new_bytes": packed.stat().st_size,
            "old_sha256": sha(BACKUP / PACK),
            "new_sha256": new_sha,
            "game_sha256": sha(game_pack),
            "changed_entries": changed,
            "old_bsp_sha16": digest(old_bsp),
            "new_bsp_sha16": digest(BSP.read_bytes()),
        },
        "all_expected": set(changed) == EXPECTED_CHANGED,
        "all_game_match": sha(source) == sha(game_pack) == new_sha,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
