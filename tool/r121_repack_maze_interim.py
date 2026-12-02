# -*- coding: utf-8 -*-
"""R121：先把修好实体的 maze_alone 装进 maze_campaign.vpk，用于生成 DCT 的中间包。

只替换 maps/maze_alone.bsp；最终三图收口时会再重打一次。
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
BACKUP = MAPS / "r121_maze_dct_backup_20261128-151938"
PACK = "maze_campaign.vpk"
STAGE = MAPS / "_r121_stage_maze_interim"
OUT = ROOT / "reports" / "r121_maze_alone_vpk_interim_audit.json"


def sha(p: Path) -> str:
    """SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def main() -> int:
    """重打中间包并校验只换一条。"""
    src = MAPS / PACK
    game_pack = GAME / "addons" / PACK
    fixed = GAME / "maps" / "maze_alone.bsp"
    if not src.exists() or not (BACKUP / PACK).exists():
        raise SystemExit("缺少 maze 包或备份")
    if sha(src) != sha(BACKUP / PACK) or sha(game_pack) != sha(BACKUP / PACK):
        raise SystemExit("源包/游戏包与备份不一致，停止")
    if not fixed.exists():
        raise SystemExit("缺少修好实体的 maze_alone.bsp")

    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    VPK(str(src)).extract_all(str(STAGE))
    shutil.copy2(fixed, STAGE / "maps" / "maze_alone.bsp")
    p = subprocess.run([str(VPK_EXE), str(STAGE)], cwd=str(MAPS), capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"vpk 失败: {p.stdout[-1000:]} {p.stderr[-1000:]}")
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    shutil.copy2(packed, src)
    shutil.copy2(packed, game_pack)

    new = VPK(str(src))
    old = VPK(str(BACKUP / PACK))
    new_info = {f.name: f for f in new.fileinfos()}
    old_info = {f.name: f for f in old.fileinfos()}
    changed = [n for n in sorted(new_info) if sha_bytes(new_info[n].read()) != sha_bytes(old_info[n].read())]
    only = changed == ["maps/maze_alone.bsp"]
    audit = {
        "round": "R121",
        "stage": "interim maze_alone entity fix",
        "entries": len(new_info),
        "pack_bytes": src.stat().st_size,
        "pack_sha256": sha(src),
        "game_sha256": sha(game_pack),
        "changed": changed,
        "only_maze_alone": only,
        "fixed_bsp_sha256": sha(fixed),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if only and audit["pack_sha256"] == audit["game_sha256"] else 1


def sha_bytes(b: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(b).hexdigest().upper()


if __name__ == "__main__":
    raise SystemExit(main())
