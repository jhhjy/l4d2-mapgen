# -*- coding: utf-8 -*-
"""R121：maze_campaign.vpk 最终重打，只替换三张 maze BSP。"""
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
STAGE = MAPS / "_r121_stage_maze_final"
OUT = ROOT / "reports" / "r121_maze_vpk_audit.json"
TARGETS = [
    (MAPS / "maze_alone.bsp", "maze_alone"),
    (MAPS / "campaign" / "maze_c2.bsp", "maze_c2"),
    (MAPS / "maze_c3.bsp", "maze_c3"),
]


def sha(p: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def shab(b: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(b).hexdigest().upper()


def main() -> int:
    """重打并校验。"""
    src = MAPS / PACK
    game_pack = GAME / "addons" / PACK
    if not src.exists() or not (BACKUP / PACK).exists():
        raise SystemExit("缺少 maze 包/备份")
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    VPK(str(src)).extract_all(str(STAGE))
    for p, m in TARGETS:
        if not p.exists():
            raise SystemExit(f"缺少 {m} BSP")
        shutil.copy2(p, STAGE / "maps" / f"{m}.bsp")
    proc = subprocess.run([str(VPK_EXE), str(STAGE)], cwd=str(MAPS), capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"vpk 失败: {proc.stdout[-1000:]} {proc.stderr[-1000:]}")
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    shutil.copy2(packed, src)
    shutil.copy2(packed, game_pack)

    new = VPK(str(src))
    old = VPK(str(BACKUP / PACK))
    ni = {f.name: f for f in new.fileinfos()}
    oi = {f.name: f for f in old.fileinfos()}
    changed = [n for n in sorted(ni) if shab(ni[n].read()) != shab(oi[n].read())]
    expect = ["maps/maze_alone.bsp", "maps/maze_c2.bsp", "maps/maze_c3.bsp"]
    audit = {
        "round": "R121",
        "entries": len(ni),
        "pack_bytes": src.stat().st_size,
        "pack_sha256": sha(src),
        "game_sha256": sha(game_pack),
        "changed": changed,
        "expected": expect,
        "only_three_mazes": changed == expect,
        "all_game_match": sha(src) == sha(game_pack),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if audit["only_three_mazes"] and audit["all_game_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
