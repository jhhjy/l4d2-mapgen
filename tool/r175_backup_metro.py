# -*- coding: utf-8 -*-
"""R175：metro_c1 角落补废弃行李箱前的 3 文件备份。

metro_c1 走 loose BSP 读取；备份源 BSP、源 VMF、游戏 loose。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r175_metro_c1_trashcan_20261129-1630")
OUT = ROOT / "reports" / "r175_backup.json"

FILES = {
    "bsp": ROOT / "maps" / "campaign" / "metro_c1.bsp",
    "vmf": ROOT / "maps" / "campaign" / "metro_c1.vmf",
    "game_loose": GAME / "maps" / "metro_c1.bsp",
}


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """复制备份并记录 BSP 头偏移。"""
    for name, path in FILES.items():
        if not path.exists():
            raise SystemExit(f"缺少 {name}: {path}")
    if sha(FILES["bsp"]) != sha(FILES["game_loose"]):
        raise SystemExit("源 BSP 与游戏 loose 不一致")

    BACKUP.mkdir(parents=True, exist_ok=True)
    shutil.copy2(FILES["bsp"], BACKUP / "bsp.bsp")
    shutil.copy2(FILES["vmf"], BACKUP / "vmf.vmf")
    shutil.copy2(FILES["game_loose"], BACKUP / "game_loose.bsp")

    raw = FILES["bsp"].read_bytes()
    h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
    result = {
        "round": "R175",
        "map": "metro_c1",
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


