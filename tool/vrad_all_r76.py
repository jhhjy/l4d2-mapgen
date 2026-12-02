# -*- coding: utf-8 -*-
"""第76轮：15 图全量 vrad 重烘焙。

只重烘焙光照，不改变几何/Cubemap/静态道具。
每张图先在临时目录编译，成功后才回写源 BSP 和游戏 loose 地图；
失败时源 BSP 保持不动，并记录日志。
"""
from __future__ import annotations

import json
import shutil
import subprocess
from collections import Counter
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS
import hashlib

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VRAD = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vrad.exe")
TMP = ROOT / "reports" / "compile_test" / "r76_vrad"
BACKUP = MAPS / "r76_all_vrad_before"

NAMES = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]


def source_bsp(name: str) -> Path:
    """城市/地铁/海岛/麦田在 campaign，迷宫在 maps 根。"""
    p = CAMPAIGN / f"{name}.bsp"
    return p if p.exists() else MAPS / f"{name}.bsp"


def light_hash(bsp_path: Path) -> tuple[int, str]:
    """返回光照块长度和 SHA256 前缀。"""
    bsp = BSP(bsp_path)
    data = bsp.lumps[BSP_LUMPS.LIGHTING].data
    return len(data), hashlib.sha256(data).hexdigest()[:16]


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    BACKUP.mkdir(parents=True, exist_ok=True)
    results = []
    for name in NAMES:
        src = source_bsp(name)
        if not src.exists():
            results.append({"map": name, "status": "missing_source"})
            print(name, "missing_source")
            continue
        src_backup = BACKUP / f"{name}.bsp"
        if not src_backup.exists():
            shutil.copy2(src, src_backup)

        probe = TMP / f"{name}.bsp"
        shutil.copy2(src, probe)
        before_len, before_hash = light_hash(src)
        before_props = len(BSP(src).props)

        proc = subprocess.run(
            [str(VRAD), "-game", str(GAME), str(probe.resolve())],
            cwd=str(VRAD.parent), capture_output=True, text=True,
            encoding="utf-8", errors="ignore",
        )
        log = TMP / f"{name}.log"
        log.write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
        errs = [
            line.strip() for line in (proc.stdout + proc.stderr).splitlines()
            if line.strip().startswith("Error") or "Error!" in line
        ]
        if proc.returncode != 0 or errs or not probe.exists():
            results.append({
                "map": name,
                "status": "failed",
                "return": proc.returncode,
                "errors": errs[:5],
                "log": str(log.relative_to(ROOT)),
            })
            print(f"{name}: FAILED ret={proc.returncode} errors={errs[:2]}")
            continue

        after_len, after_hash = light_hash(probe)
        after_props = len(BSP(probe).props)
        if before_props != after_props:
            results.append({
                "map": name,
                "status": "prop_mismatch",
                "before_props": before_props,
                "after_props": after_props,
            })
            print(f"{name}: PROP_MISMATCH {before_props} -> {after_props}")
            continue

        shutil.copy2(probe, src)
        game_map = GAME / "maps" / f"{name}.bsp"
        shutil.copy2(probe, game_map)
        result = {
            "map": name,
            "status": "ok",
            "before_size": src_backup.stat().st_size,
            "after_size": probe.stat().st_size,
            "props": after_props,
            "light_before_len": before_len,
            "light_before_hash": before_hash,
            "light_after_len": after_len,
            "light_after_hash": after_hash,
            "return": proc.returncode,
            "errors": errs,
            "log": str(log.relative_to(ROOT)),
        }
        results.append(result)
        print(
            f"{name}: OK props={after_props} light={before_hash}->{after_hash} "
            f"size={probe.stat().st_size}"
        )

    out = {
        "round": 76,
        "maps": results,
        "ok": sum(1 for r in results if r.get("status") == "ok"),
        "failed": sum(1 for r in results if r.get("status") == "failed"),
        "prop_mismatch": sum(1 for r in results if r.get("status") == "prop_mismatch"),
    }
    path = ROOT / "reports" / "compile_test" / "r76_vrad.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"WROTE {path.relative_to(ROOT)} ok={out['ok']} failed={out['failed']}")


if __name__ == "__main__":
    main()
