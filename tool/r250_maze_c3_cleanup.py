# -*- coding: utf-8 -*-
"""R250 收尾：清理相机临时 BSP/NAV、编译 staging 与可再生成中间文件；保留备份和正式产物。"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
STAGE = Path(r"D:\L4D2_Work\r250_maze_c3_stage")
BACKUP = Path(r"D:\L4D2_Work\r250_maze_c3_lowdeck_20261201-122323")
OUT = ROOT / "reports" / "r250_maze_c3_cleanup.json"


def sha(path: Path) -> str:
    """返回文件 SHA256（大写）。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    """删除已知临时文件，清理可再生成的 staging，保留备份。"""
    before = {}
    removed = []
    targets = []
    for stem in ("_r250_camera_before", "_r250_camera_after", "_r250_view_after"):
        targets.extend([MAPS / f"{stem}.bsp", MAPS / f"{stem}.nav"])
    targets.extend([MAPS / f"{stem}.prt" for stem in ("_r250_camera_before", "_r250_camera_after", "_r250_view_after")])
    for path in targets:
        if path.exists():
            before[str(path)] = path.stat().st_size
            path.unlink()
            removed.append(str(path))
    script = GAME / "scripts" / "vscripts" / "r250_camera.nut"
    if script.exists():
        before[str(script)] = script.stat().st_size
        script.unlink()
        removed.append(str(script))
    if STAGE.exists():
        before[str(STAGE)] = sum(p.stat().st_size for p in STAGE.rglob("*") if p.is_file())
        shutil.rmtree(STAGE)
        removed.append(str(STAGE))
    # 只允许删测试相机 residue，不删正式 maps/campaign 或备份。
    leftovers = sorted(str(p) for p in MAPS.glob("*r250*"))
    addons = sorted(p.name for p in (GAME / "addons").glob("*.vpk") if "maze" in p.name.lower())
    game_bsp = GAME / "maps" / "maze_c3.bsp"
    result = {
        "round": "R250",
        "removed_count": len(removed),
        "removed": removed,
        "removed_bytes": sum(before.values()),
        "remaining_r250_paths": leftovers,
        "game_addons_maze_vpk": addons,
        "game_bsp_exists": game_bsp.exists(),
        "game_bsp_bytes": game_bsp.stat().st_size if game_bsp.exists() else 0,
        "game_bsp_sha256": sha(game_bsp) if game_bsp.exists() else "",
        "backup_kept": BACKUP.exists(),
        "backup_files": sorted(p.name for p in BACKUP.iterdir()) if BACKUP.exists() else [],
        "pass": (not leftovers and not addons and game_bsp.exists()
                 and game_bsp.stat().st_size == 15805799
                 and sha(game_bsp) == "768A177D445FAE92EA3300B53EAD8B49C8CD7F75F8F52A420123CE49A7AE6175"),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
