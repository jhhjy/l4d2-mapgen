# -*- coding: utf-8 -*-
"""R172：skyscraper_c2 检修盖旁加警示锥前的 3 文件备份。

该主题无战役 VPK，游戏按 loose BSP 读取；备份源 BSP、源 VMF、游戏 loose。
同时记录 BSP 头 ENT/PAK 偏移，注入脚本必须与之一致。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r172_skyscraper_c2_manhole_cone_20261129-1346")
OUT = ROOT / "reports" / "r172_backup.json"

FILES = {
    "bsp": ROOT / "maps" / "campaign" / "skyscraper_c2.bsp",
    "vmf": ROOT / "maps" / "campaign" / "skyscraper_c2.vmf",
    "game_loose": GAME / "maps" / "skyscraper_c2.bsp",
}


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """复制备份并记录 BSP 头关键偏移。"""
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
        "round": "R172",
        "map": "skyscraper_c2",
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
