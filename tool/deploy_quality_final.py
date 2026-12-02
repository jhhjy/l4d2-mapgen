# -*- coding: utf-8 -*-
"""把 11 张 final 质量烘焙后的 BSP 部署到 L4D2 游戏目录，并做哈希校验。
用法: python tool/deploy_quality_final.py
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps")
REPORT = ROOT / "reports" / "all_maps_quality_final_bake_20261124.json"
OUT = ROOT / "reports" / "quality_deploy_20261124.json"
BACKUP = GAME / "_quality_backup_20261124"

MAPS = [
    ("skyscraper_c1", ROOT / "maps/campaign/skyscraper_c1.bsp", GAME / "skyscraper_c1.bsp"),
    ("skyscraper_c2", ROOT / "maps/campaign/skyscraper_c2.bsp", GAME / "skyscraper_c2.bsp"),
    ("skyscraper_c3", ROOT / "maps/campaign/skyscraper_c3.bsp", GAME / "skyscraper_c3.bsp"),
    ("metro_c1", ROOT / "maps/campaign/metro_c1.bsp", GAME / "metro_c1.bsp"),
    ("metro_c2", ROOT / "maps/campaign/metro_c2.bsp", GAME / "metro_c2.bsp"),
    ("metro_c3", ROOT / "maps/campaign/metro_c3.bsp", GAME / "metro_c3.bsp"),
    ("maze_alone", ROOT / "maps/maze_alone.bsp", GAME / "maze_alone.bsp"),
    ("island_c1", ROOT / "maps/campaign/island_c1.bsp", GAME / "island_c1.bsp"),
    ("island_c2", ROOT / "maps/campaign/island_c2.bsp", GAME / "island_c2.bsp"),
    ("island_c3", ROOT / "maps/campaign/island_c3.bsp", GAME / "island_c3.bsp"),
    ("wheat_c1", ROOT / "maps/campaign/wheat_c1.bsp", GAME / "wheat_c1.bsp"),
]


def sha1(path: Path) -> str:
    h = hashlib.sha1()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main() -> int:
    batch = {x["map"]: x for x in json.loads(REPORT.read_text(encoding="utf-8"))}
    bad = [k for k, v in batch.items() if not v.get("ok") or not v.get("entity_same") or not v.get("pvs_same")]
    if bad:
        raise SystemExit(f"批次未全部通过，拒绝部署: {bad}")
    BACKUP.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, src, dst in MAPS:
        if not src.exists() or not dst.exists():
            raise SystemExit(f"缺文件: {src} 或 {dst}")
        old = BACKUP / f"{dst.name}.game-before-quality-deploy.bsp"
        if not old.exists():
            shutil.copy2(dst, old)
        shutil.copy2(src, dst)
        rows.append({
            "map": name,
            "src": str(src),
            "dst": str(dst),
            "src_sha1": sha1(src),
            "dst_sha1": sha1(dst),
            "same": sha1(src) == sha1(dst),
            "bytes": dst.stat().st_size,
        })
        print(f"{name}: {dst.stat().st_size} bytes same={rows[-1]['same']}")
    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
