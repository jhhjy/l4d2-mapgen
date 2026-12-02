# -*- coding: utf-8 -*-
"""R251：清理临时相机 BSP/NAV、staging 与诊断图/脚本，保留正式源、备份和报告。"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = ROOT / "reports" / "r251_skyscraper_c2_cleanup.json"

TARGETS = [
    ROOT / "maps" / "_r251_camera_before.bsp",
    ROOT / "maps" / "_r251_camera_before.nav",
    ROOT / "maps" / "_r251_camera_after.bsp",
    ROOT / "maps" / "_r251_camera_after.nav",
    Path(r"D:\L4D2_Work\r251_skyscraper_c2_stage"),
    ROOT / "reports" / "r251_skyscraper_c2_deck_after_boost.png",
    ROOT / "tool" / "r251_probe_solids.py",
    ROOT / "tool" / "r251_probe_lights.py",
    ROOT / "tool" / "r251_boost_after.py",
    GAME / "scripts" / "vscripts" / "r251_camera.nut",
]


def size_of(p: Path) -> int:
    """文件或目录总字节。"""
    if p.is_dir():
        return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
    return p.stat().st_size if p.exists() else 0


def main() -> int:
    """删除白名单临时项，输出审计。"""
    rows = []
    removed_bytes = 0
    for p in TARGETS:
        exists = p.exists()
        n = size_of(p) if exists else 0
        if exists:
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
            removed_bytes += n
        rows.append({"path": str(p), "existed": exists, "bytes": n})
    pass_ = not any(Path(r["path"]).exists() for r in rows)
    audit = {
        "round": "R251",
        "map": "skyscraper_c2",
        "removed_items": sum(1 for r in rows if r["existed"]),
        "removed_bytes": removed_bytes,
        "rows": rows,
        "game_camera_script_exists": (GAME / "scripts" / "vscripts" / "r251_camera.nut").exists(),
        "pass": pass_,
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if pass_ else 1


if __name__ == "__main__":
    raise SystemExit(main())
