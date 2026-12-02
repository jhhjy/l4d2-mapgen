# -*- coding: utf-8 -*-
"""R124：把带 DCT 的 wheat_c2 精确替换进 wheat_campaign.vpk。"""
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
BACKUP = MAPS / "r124_wheat_c2_vpk_backup_20261128-154645"
STAGE = MAPS / "_r124_stage_wheat_c2"
OUT = ROOT / "reports" / "r124_wheat_c2_vpk_audit.json"
TARGET = MAPS / "campaign" / "wheat_c2.bsp"
EXPECTED_CHANGED = {"maps/wheat_c2.bsp"}


def sha(path: Path) -> str:
    """完整 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """短哈希。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main() -> int:
    """重打 VPK、校验并写回。"""
    source = MAPS / PACK
    game_pack = GAME / "addons" / PACK
    game_c2 = GAME / "maps" / "wheat_c2.bsp"

    if not TARGET.exists():
        raise SystemExit("缺少 wheat_c2 当前 BSP")
    if not source.exists() or not game_pack.exists():
        raise SystemExit("缺少源包或游戏包")
    if not (BACKUP / PACK).exists():
        raise SystemExit("备份缺少原包")
    if sha(source) != sha(BACKUP / PACK) or sha(game_pack) != sha(BACKUP / PACK):
        raise SystemExit("源包/游戏包与 R124 备份不一致，停止写回")

    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)

    pack = VPK(str(source))
    old_names = sorted(pack.filenames())
    old_entries = {n: digest(pack[n].read()) for n in old_names}
    old_c2 = pack["maps/wheat_c2.bsp"].read()
    pack.extract_all(str(STAGE))
    print(f"解包 {len(old_names)} 条；旧 c2 {len(old_c2)} B / {digest(old_c2)}")

    shutil.copy2(TARGET, STAGE / "maps" / "wheat_c2.bsp")
    print(f"替换 maps/wheat_c2.bsp -> {TARGET.stat().st_size} B / {sha(TARGET)[:16]}")

    p = subprocess.run([str(VPK_EXE), str(STAGE)], cwd=str(MAPS), capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"vpk 失败: {p.stdout[-1200:]} {p.stderr[-1200:]}")
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    if not packed.exists():
        raise RuntimeError(f"找不到重打产物 {packed}")

    new_pack = VPK(str(packed))
    new_names = sorted(new_pack.filenames())
    if new_names != old_names:
        raise RuntimeError(f"条目列表变化 {len(old_names)} -> {len(new_names)}")
    changed = [n for n in old_names if digest(new_pack[n].read()) != old_entries[n]]
    if set(changed) != EXPECTED_CHANGED:
        raise RuntimeError(f"变化条目异常 {changed}")
    if digest(new_pack["maps/wheat_c2.bsp"].read()) != digest(TARGET.read_bytes()):
        raise RuntimeError("包内 c2 BSP 与当前 BSP 不一致")

    old_bytes = (BACKUP / PACK).stat().st_size
    new_bytes = packed.stat().st_size
    new_sha = sha(packed)
    shutil.copy2(packed, source)
    shutil.copy2(packed, game_pack)
    if sha(source) != sha(game_pack):
        raise RuntimeError("源包与游戏 addons 哈希不一致")
    if sha(TARGET) != sha(game_c2):
        raise RuntimeError("项目 c2 与游戏 loose c2 哈希不一致")

    result = {
        "round": "R124",
        "change": "replace only maps/wheat_c2.bsp in wheat_campaign.vpk with current DCT BSP",
        "backup": str(BACKUP),
        "bsp": {"path": str(TARGET), "bytes": TARGET.stat().st_size, "sha256": sha(TARGET)},
        "game_loose_bsp": {"path": str(game_c2), "bytes": game_c2.stat().st_size, "sha256": sha(game_c2)},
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
            "old_c2_entry_sha16": digest(old_c2),
            "new_c2_entry_sha16": digest(new_pack["maps/wheat_c2.bsp"].read()),
        },
        "all_expected": set(changed) == EXPECTED_CHANGED,
        "all_game_match": sha(source) == sha(game_pack) == new_sha,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
