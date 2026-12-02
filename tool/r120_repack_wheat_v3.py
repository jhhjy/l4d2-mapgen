# -*- coding: utf-8 -*-
"""R120：把补好 dct 的 wheat_c1/c3 精确装入 wheat_campaign.vpk。

只替换 maps/wheat_c1.bsp 与 maps/wheat_c3.bsp；其余 199 条逐条哈希比对；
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

PACK = "wheat_campaign.vpk"
BACKUP = MAPS / "r120_wheat_gamelump_backup_20261128-151124"
STAGE = MAPS / "_r120_stage_wheat_campaign_v3"
OUT = ROOT / "reports" / "r120_wheat_gamelump_vpk_audit.json"
EXPECTED_CHANGED = {"maps/wheat_c1.bsp", "maps/wheat_c3.bsp"}
TARGETS = [MAPS / "campaign" / "wheat_c1.bsp", MAPS / "campaign" / "wheat_c3.bsp"]


def sha(path: Path) -> str:
    """完整 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """短哈希。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main() -> int:
    """重打并写审计。"""
    source = MAPS / PACK
    game_pack = GAME / "addons" / PACK
    game_c1 = GAME / "maps" / "wheat_c1.bsp"
    game_c3 = GAME / "maps" / "wheat_c3.bsp"

    if not all(p.exists() for p in TARGETS):
        raise SystemExit("缺少 R120 最终 BSP")
    if not source.exists() or not game_pack.exists():
        raise SystemExit("缺少源包/游戏包")
    if not (BACKUP / PACK).exists():
        raise SystemExit("R120 备份缺少原包")
    if sha(source) != sha(BACKUP / PACK) or sha(game_pack) != sha(BACKUP / PACK):
        raise SystemExit("源包/游戏包与 R120 备份不一致，停止写回")

    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)

    pack = VPK(source)
    old_names = sorted(pack.filenames())
    old_entries = {n: digest(pack[n].read()) for n in old_names}
    old_c1 = pack["maps/wheat_c1.bsp"].read()
    old_c3 = pack["maps/wheat_c3.bsp"].read()
    pack.extract_all(str(STAGE))
    print(f"解包 {len(old_names)} 条；旧 c1 {len(old_c1)} B / {digest(old_c1)}；旧 c3 {len(old_c3)} B / {digest(old_c3)}")

    for target in TARGETS:
        shutil.copy2(target, STAGE / "maps" / target.name)
        print(f"替换 maps/{target.name} -> {target.stat().st_size} B / {sha(target)[:16]}")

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
    if digest(new_pack["maps/wheat_c1.bsp"].read()) != digest(TARGETS[0].read_bytes()):
        raise RuntimeError("包内 c1 BSP 与新 BSP 不一致")
    if digest(new_pack["maps/wheat_c3.bsp"].read()) != digest(TARGETS[1].read_bytes()):
        raise RuntimeError("包内 c3 BSP 与新 BSP 不一致")

    old_bytes = (BACKUP / PACK).stat().st_size
    new_bytes = packed.stat().st_size
    new_sha = sha(packed)
    shutil.copy2(packed, source)
    shutil.copy2(packed, game_pack)
    shutil.copy2(TARGETS[0], game_c1)
    shutil.copy2(TARGETS[1], game_c3)
    if sha(source) != sha(game_pack):
        raise RuntimeError("源包与游戏 addons 哈希不一致")
    if sha(TARGETS[0]) != sha(game_c1) or sha(TARGETS[1]) != sha(game_c3):
        raise RuntimeError("源 BSP 与游戏 loose BSP 哈希不一致")

    result = {
        "round": "R120c",
        "maps": ["wheat_c1", "wheat_c3"],
        "change": "native dct injected into wheat_c1/c3; replace only two BSP entries in wheat_campaign.vpk",
        "backup": str(BACKUP),
        "bsp": [
            {"map": "wheat_c1", "path": str(TARGETS[0]), "bytes": TARGETS[0].stat().st_size, "sha256": sha(TARGETS[0])},
            {"map": "wheat_c3", "path": str(TARGETS[1]), "bytes": TARGETS[1].stat().st_size, "sha256": sha(TARGETS[1])},
        ],
        "game_loose_bsp": [
            {"map": "wheat_c1", "path": str(game_c1), "bytes": game_c1.stat().st_size, "sha256": sha(game_c1)},
            {"map": "wheat_c3", "path": str(game_c3), "bytes": game_c3.stat().st_size, "sha256": sha(game_c3)},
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
            "old_c1_entry_sha16": digest(old_c1),
            "old_c3_entry_sha16": digest(old_c3),
            "new_c1_entry_sha16": digest(new_pack["maps/wheat_c1.bsp"].read()),
            "new_c3_entry_sha16": digest(new_pack["maps/wheat_c3.bsp"].read()),
        },
        "all_expected": set(changed) == EXPECTED_CHANGED,
        "all_game_match": sha(source) == sha(game_pack) == new_sha,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

