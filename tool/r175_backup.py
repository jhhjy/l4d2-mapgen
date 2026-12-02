# -*- coding: utf-8 -*-
"""R175：island_c3 加汽油桶前的 5 文件备份。

先确认源 BSP/VMF、island 战役包、游戏 addon、游戏 loose 存在且同哈希，
再复制到 D 盘；同时读出 BSP 的 ENT/PAK 偏移，后续注入脚本必须与之一致。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r175_island_c3_sleepingbag_20261129-1540")
OUT = ROOT / "reports" / "r175_backup.json"

FILES = {
    "bsp": ROOT / "maps" / "campaign" / "island_c3.bsp",
    "vmf": ROOT / "maps" / "campaign" / "island_c3.vmf",
    "vpk": ROOT / "maps" / "island_campaign.vpk",
    "game_addon": GAME / "addons" / "island_campaign.vpk",
    "game_loose": GAME / "maps" / "island_c3.bsp",
}


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """复制备份并记录 BSP 头关键偏移。"""
    for name, path in FILES.items():
        if not path.exists():
            raise SystemExit(f"缺少 {name}: {path}")
    if sha(FILES["vpk"]) != sha(FILES["game_addon"]):
        raise SystemExit("源 VPK 与游戏 addon 不一致")
    if sha(FILES["bsp"]) != sha(FILES["game_loose"]):
        raise SystemExit("源 BSP 与游戏 loose 不一致")

    BACKUP.mkdir(parents=True, exist_ok=True)
    for name, path in FILES.items():
        shutil.copy2(path, BACKUP / f"{name}{path.suffix}")

    raw = FILES["bsp"].read_bytes()
    h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
    result = {
        "round": "R175",
        "map": "island_c3",
        "backup_dir": str(BACKUP),
        "files": {
            name: {"bytes": path.stat().st_size, "sha256": sha(path), "path": str(path)}
            for name, path in FILES.items()
        },
        "bsp_header": {
            "file_bytes": len(raw),
            "ent_offset": h[0][0],
            "ent_length": h[0][1],
            "pak_offset": h[40][0],
            "pak_length": h[40][1],
            "ent_plus_len": h[0][0] + h[0][1],
        },
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()


