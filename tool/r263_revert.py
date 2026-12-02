# -*- coding: utf-8 -*-
"""R263：归档失败侧坡并回退到 R261 正式基线。

失败证据：R263 新 BSP/NAV 在低区侧坡只生成一个孤立 NAV 面
（center 2212.5,1562.5,22.1，四向连接全 0），低区仍不通。
回退内容：VMF/BSP/NAV 与游戏副本全部回到 R261 正式哈希，
不重打 VPK（R262 包内就是 R261 资产，包完整性保持不变）。
"""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BACKUP = Path(r"D:\L4D2_Work\r263_maze_side_apron_20261202-000857")
GAME_MAPS = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps")
OUT = ROOT / "reports" / "r263_revert.json"

# R261 正式哈希（回退目标）。
EXPECT = {
    "vmf": (1_870_415, "EB275862EAC877AA0A89EC5D6032C1694C0A3FBE8548545B1291E4D7920A516A"),
    "bsp": (10_543_668, "381C39B0046D9D21D1F4A1C4D0BB9D004A72260807B88D6111F79B72A0696E9E"),
    "nav": (292_346, "5BFA7F178924AFC0B34F1C77E9E45B8F0426A1DA4B14B0AC9F032CAD0CEC7EDF"),
}


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def main() -> int:
    """归档失败版，恢复 R261 文件并核验。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    failed = Path(rf"D:\L4D2_Work\r263_side_apron_failed_{started}")
    failed.mkdir(parents=True, exist_ok=True)
    for p, name in ((ROOT / "maps" / "maze_alone.vmf", "maze_alone_r263_failed.vmf"),
                    (ROOT / "maps" / "maze_alone.bsp", "maze_alone_r263_failed.bsp"),
                    (ROOT / "maps" / "maze_alone.nav", "maze_alone_r263_failed.nav"),
                    (GAME_MAPS / "maze_alone.bsp", "game_r263_failed.bsp"),
                    (GAME_MAPS / "maze_alone.nav", "game_r263_failed.nav")):
        if p.exists():
            shutil.copy2(p, failed / name)

    # 恢复工程文件。
    shutil.copy2(BACKUP / "maze_alone_pre_apron.vmf", ROOT / "maps" / "maze_alone.vmf")
    shutil.copy2(BACKUP / "maze_alone_pre_apron.bsp", ROOT / "maps" / "maze_alone.bsp")
    shutil.copy2(BACKUP / "maze_alone_pre_apron.nav", ROOT / "maps" / "maze_alone.nav")
    # 恢复游戏副本。
    shutil.copy2(BACKUP / "game_pre_apron.bsp", GAME_MAPS / "maze_alone.bsp")
    shutil.copy2(BACKUP / "game_pre_apron.nav", GAME_MAPS / "maze_alone.nav")

    # 清理临时 NAV 查询探针。
    for name in ("_r263_nav_query.bsp", "_r263_nav_query.nav"):
        (ROOT / "maps" / name).unlink(missing_ok=True)

    result = {"failed_archive": str(failed), "files": {}}
    for key, name in (("vmf", "maze_alone.vmf"), ("bsp", "maze_alone.bsp"), ("nav", "maze_alone.nav")):
        p = ROOT / "maps" / name
        size, digest = EXPECT[key]
        ok = p.stat().st_size == size and sha(p) == digest
        result["files"][key] = {
            "bytes": p.stat().st_size,
            "sha256": sha(p),
            "expect_bytes": size,
            "expect_sha256": digest,
            "match": ok,
        }
    result["game_bsp_match"] = sha(GAME_MAPS / "maze_alone.bsp") == EXPECT["bsp"][1]
    result["game_nav_match"] = sha(GAME_MAPS / "maze_alone.nav") == EXPECT["nav"][1]
    result["probe_clean"] = not (ROOT / "maps" / "_r263_nav_query.bsp").exists()
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if all(v["match"] for v in result["files"].values()) and result["game_bsp_match"] and result["game_nav_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
