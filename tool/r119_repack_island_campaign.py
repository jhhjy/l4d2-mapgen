# -*- coding: utf-8 -*-
"""R119：把补好 dct 的 island_c1/c2 精确装入 island_campaign.vpk。

只替换 maps/island_c1.bsp 与 maps/island_c2.bsp；其它 187 条逐条哈希比对；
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
BACKUP = MAPS / "r119_island_dct_backup_20261128-144441"
STAGE = MAPS / "_r119_stage_island_campaign"
OUT = ROOT / "reports" / "r119_island_dct_vpk_audit.json"
EXPECTED_CHANGED = {"maps/island_c1.bsp", "maps/island_c2.bsp"}
TARGETS = [MAPS / "campaign" / "island_c1.bsp", MAPS / "campaign" / "island_c2.bsp"]


def sha(path: Path) -> str:
    """返回完整 SHA256，统一大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """返回内容短哈希。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main() -> int:
    """执行精确重打并写审计。"""
    source = MAPS / PACK
    game_pack = GAME / "addons" / PACK
    game_bsp_c1 = GAME / "maps" / "island_c1.bsp"
    game_bsp_c2 = GAME / "maps" / "island_c2.bsp"

    if not all(p.exists() for p in TARGETS):
        raise SystemExit("缺少 R119 最终 BSP")
    if not source.exists() or not game_pack.exists():
        raise SystemExit("缺少源包/游戏包")
    if not (BACKUP / PACK).exists():
        raise SystemExit("R119 备份缺少原包")

    if sha(source) != sha(BACKUP / PACK):
        raise SystemExit("源包与 R119 备份不一致，停止写回")
    if sha(game_pack) != sha(BACKUP / PACK):
        raise SystemExit("游戏包与 R119 备份不一致，停止写回")

    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)

    pack = VPK(source)
    old_names = sorted(pack.filenames())
    old_entries = {name: digest(pack[name].read()) for name in old_names}
    old_bsp_c1 = pack["maps/island_c1.bsp"].read()
    old_bsp_c2 = pack["maps/island_c2.bsp"].read()
    pack.extract_all(str(STAGE))
    print(f"解包 {len(old_names)} 条；旧 c1 BSP {len(old_bsp_c1)} B / {digest(old_bsp_c1)}；旧 c2 BSP {len(old_bsp_c2)} B / {digest(old_bsp_c2)}")

    for target in TARGETS:
        rel = f"maps/{target.name}"
        shutil.copy2(target, STAGE / "maps" / target.name)
        print(f"替换 {rel} -> {target.stat().st_size} B / {sha(target)[:16]}")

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
    changed = [name for name in old_names if digest(new_pack[name].read()) != old_entries[name]]
    if set(changed) != EXPECTED_CHANGED:
        raise RuntimeError(f"变化条目异常 {changed}")
    new_bsp_c1 = new_pack["maps/island_c1.bsp"].read()
    new_bsp_c2 = new_pack["maps/island_c2.bsp"].read()
    if digest(new_bsp_c1) != digest(TARGETS[0].read_bytes()):
        raise RuntimeError("包内 c1 BSP 与新 BSP 哈希不一致")
    if digest(new_bsp_c2) != digest(TARGETS[1].read_bytes()):
        raise RuntimeError("包内 c2 BSP 与新 BSP 哈希不一致")

    old_bytes = (BACKUP / PACK).stat().st_size
    new_bytes = packed.stat().st_size
    new_sha = sha(packed)
    shutil.copy2(packed, source)
    shutil.copy2(packed, game_pack)
    shutil.copy2(TARGETS[0], game_bsp_c1)
    shutil.copy2(TARGETS[1], game_bsp_c2)
    if sha(source) != sha(game_pack):
        raise RuntimeError("源包与游戏 addons 哈希不一致")
    if sha(TARGETS[0]) != sha(game_bsp_c1) or sha(TARGETS[1]) != sha(game_bsp_c2):
        raise RuntimeError("源 BSP 与游戏 loose BSP 哈希不一致")

    result = {
        "round": "R119",
        "maps": ["island_c1", "island_c2"],
        "change": "native stringtable_dictionary.dct injected into both BSP PAKFILEs; replace only two BSP entries in island_campaign.vpk",
        "backup": str(BACKUP),
        "bsp": [
            {"map": "island_c1", "path": str(TARGETS[0]), "bytes": TARGETS[0].stat().st_size, "sha256": sha(TARGETS[0])},
            {"map": "island_c2", "path": str(TARGETS[1]), "bytes": TARGETS[1].stat().st_size, "sha256": sha(TARGETS[1])},
        ],
        "game_loose_bsp": [
            {"map": "island_c1", "path": str(game_bsp_c1), "bytes": game_bsp_c1.stat().st_size, "sha256": sha(game_bsp_c1)},
            {"map": "island_c2", "path": str(game_bsp_c2), "bytes": game_bsp_c2.stat().st_size, "sha256": sha(game_bsp_c2)},
        ],
        "pack": {
            "path": str(source),
            "entries": len(new_names),
            "old_bytes": old_bytes,
            "new_bytes": new_bytes,
            "delta_bytes": new_bytes - old_bytes,
            "old_sha256": sha(BACKUP / PACK),
            "new_sha256": new_sha,
            "game_sha256": sha(game_pack),
            "changed_entries": changed,
            "old_c1_bsp_entry_sha16": digest(old_bsp_c1),
            "old_c2_bsp_entry_sha16": digest(old_bsp_c2),
            "new_c1_bsp_entry_sha16": digest(new_bsp_c1),
            "new_c2_bsp_entry_sha16": digest(new_bsp_c2),
        },
        "all_expected": set(changed) == EXPECTED_CHANGED,
        "all_game_match": sha(source) == sha(game_pack) == new_sha,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
