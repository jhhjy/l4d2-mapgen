# -*- coding: utf-8 -*-
"""R113：把补好 stringtable 字典的 island_c3.bsp 精确装入 island_campaign.vpk。

原则：解包当前 189 条；只替换 maps/island_c3.bsp；重打后仅该条目变化；
源包/游戏 addons 同哈希；游戏 loose BSP 同步；失败不写回。
"""
from __future__ import annotations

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
BSP = MAPS / "campaign" / "island_c3.bsp"
INJECTED = MAPS / "campaign" / "_r113_island_c3_dct.bsp"
BACKUP = next((MAPS).glob("r113_dct_backup_*"))
STAGE = MAPS / "_r113_stage_island_campaign"
OUT = ROOT / "reports" / "r113_island_c3_vpk_audit.json"
EXPECTED_CHANGED = {"maps/island_c3.bsp"}


def sha(path: Path) -> str:
    """返回完整 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """返回短哈希，便于审计对照。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main() -> int:
    """执行精确重打并写审计。"""
    source = MAPS / PACK
    game_pack = GAME / "addons" / PACK
    game_bsp = GAME / "maps" / "island_c3.bsp"
    if not BACKUP:
        raise SystemExit("缺少 R113 备份目录")
    if not INJECTED.exists():
        raise SystemExit("缺少注入后的 BSP")
    if not source.exists() or not game_pack.exists():
        raise SystemExit("缺少源包/游戏包")

    # 写回前确认当前包仍是本轮备份版本，避免覆盖别的轮次产物。
    if sha(source) != sha(BACKUP / "source_island_campaign.vpk"):
        raise SystemExit("源包与 R113 备份不一致，停止写回")
    if sha(game_pack) != sha(BACKUP / "game_addons_island_campaign.vpk"):
        raise SystemExit("游戏包与 R113 备份不一致，停止写回")

    # 正式写入前先把注入版 BSP 落到工程源路径，供重打脚本使用。
    shutil.copy2(INJECTED, BSP)
    if sha(BSP) != sha(INJECTED):
        raise SystemExit("BSP 写回后哈希不一致")

    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)

    pack = VPK(source)
    old_names = sorted(pack.filenames())
    old_entries = {n: digest(pack[n].read()) for n in old_names}
    old_bsp = pack["maps/island_c3.bsp"].read()
    pack.extract_all(str(STAGE))
    print(f"解包 {len(old_names)} 条；旧 BSP {len(old_bsp)} B / {digest(old_bsp)}")

    shutil.copy2(BSP, STAGE / "maps" / "island_c3.bsp")
    print(f"替换 maps/island_c3.bsp -> {BSP.stat().st_size} B / {sha(BSP)[:16]}")

    p = subprocess.run([str(VPK_EXE), str(STAGE)], cwd=str(MAPS), capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"vpk 失败: {p.stdout[-1200:]} {p.stderr[-1200:]}")
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    if not packed.exists():
        raise RuntimeError(f"找不到重打产物 {packed}")

    new_pack = VPK(packed)
    new_names = sorted(new_pack.filenames())
    if new_names != old_names:
        raise RuntimeError(f"条目列表变化 {len(old_names)} -> {len(new_names)}")
    changed = [n for n in old_names if digest(new_pack[n].read()) != old_entries[n]]
    if set(changed) != EXPECTED_CHANGED:
        raise RuntimeError(f"变化条目异常 {changed}")
    new_bsp_entry = new_pack["maps/island_c3.bsp"].read()
    if digest(new_bsp_entry) != digest(BSP.read_bytes()):
        raise RuntimeError("包内 BSP 与新 BSP 哈希不一致")

    old_bytes = (BACKUP / "source_island_campaign.vpk").stat().st_size
    new_bytes = packed.stat().st_size
    new_sha = sha(packed)
    shutil.copy2(packed, source)
    shutil.copy2(packed, game_pack)
    shutil.copy2(BSP, game_bsp)
    if sha(source) != sha(game_pack):
        raise RuntimeError("源包与游戏 addons 哈希不一致")
    if sha(BSP) != sha(game_bsp):
        raise RuntimeError("源 BSP 与游戏 loose BSP 哈希不一致")

    result = {
        "round": "R113",
        "map": "island_c3",
        "change": "inject native stringtable_dictionary.dct into BSP PAKFILE; replace only BSP in island_campaign.vpk",
        "backup": str(BACKUP),
        "bsp": {
            "path": str(BSP),
            "bytes": BSP.stat().st_size,
            "sha256": sha(BSP),
        },
        "game_loose_bsp": {
            "path": str(game_bsp),
            "bytes": game_bsp.stat().st_size,
            "sha256": sha(game_bsp),
        },
        "pack": {
            "path": str(source),
            "entries": len(new_names),
            "old_bytes": old_bytes,
            "new_bytes": new_bytes,
            "delta_bytes": new_bytes - old_bytes,
            "old_sha256": sha(BACKUP / "source_island_campaign.vpk"),
            "new_sha256": new_sha,
            "game_sha256": sha(game_pack),
            "changed_entries": changed,
            "old_bsp_entry_sha16": digest(old_bsp),
            "new_bsp_entry_sha16": hashlib.sha256(new_bsp_entry).hexdigest()[:16].upper(),
        },
        "all_expected": set(changed) == EXPECTED_CHANGED,
        "all_game_match": sha(source) == sha(game_pack) == new_sha,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
