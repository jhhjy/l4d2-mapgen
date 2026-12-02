# -*- coding: utf-8 -*-
"""R251：更新 D 盘备份清单，加入最终 VMF 与 post BSP/NAV。"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BACKUP = Path(r"D:\L4D2_Work\r251_skyscraper_c2_roofdeck_20261201-131044")
FINAL_VMF = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
COPY_VMF = BACKUP / "skyscraper_c2_final.vmf"


def sha(path: Path) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def row(path: Path) -> dict:
    """文件记录。"""
    return {"name": path.name, "bytes": path.stat().st_size, "sha256": sha(path)}


def main() -> int:
    """复制最终 VMF 并写两份清单。"""
    shutil.copy2(FINAL_VMF, COPY_VMF)
    files = [
        BACKUP / "game_skyscraper_c2_pre.bsp",
        BACKUP / "game_skyscraper_c2_pre.nav",
        BACKUP / "skyscraper_c2_pre.bsp",
        BACKUP / "skyscraper_c2_pre.vmf",
        BACKUP / "game_skyscraper_c2_post.bsp",
        BACKUP / "game_skyscraper_c2_post.nav",
        COPY_VMF,
    ]
    manifest = {
        "round": "R251",
        "map": "skyscraper_c2",
        "backup_dir": str(BACKUP),
        "created": "2026-12-01T13:10:44.1498083+08:00",
        "updated_for_final": "2026-12-01T13:52:00+08:00",
        "notes": "pre=检修台前原图；post=带灯最终 BSP/旧 NAV；final VMF=带台/灯/补回井盖的 campaign VMF",
        "files": [row(p) for p in files],
    }
    text = json.dumps(manifest, ensure_ascii=False, indent=2)
    (BACKUP / "backup_manifest.json").write_text(text, encoding="utf-8")
    (ROOT / "reports" / "r251_backup_final.json").write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
