# -*- coding: utf-8 -*-
"""11 图统一重烘焙 final 光照：先 LDR，再 HDR；只改光照相关 lump。
用法: python tool/quality_bake_all.py
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
import subprocess
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME_ROOT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
GAME_DIR = GAME_ROOT / "left4dead2"
VRAD = GAME_ROOT / "bin" / "vrad.exe"
BACKUP = ROOT / "maps" / "_quality_backup_20261124"
OUT = ROOT / "reports" / "all_maps_quality_final_bake_20261124.json"

MAPS = [
    ("skyscraper_c1", ROOT / "maps/campaign/skyscraper_c1.bsp"),
    ("skyscraper_c2", ROOT / "maps/campaign/skyscraper_c2.bsp"),
    ("skyscraper_c3", ROOT / "maps/campaign/skyscraper_c3.bsp"),
    ("metro_c1", ROOT / "maps/campaign/metro_c1.bsp"),
    ("metro_c2", ROOT / "maps/campaign/metro_c2.bsp"),
    ("metro_c3", ROOT / "maps/campaign/metro_c3.bsp"),
    ("maze_alone", ROOT / "maps/maze_alone.bsp"),
    ("island_c1", ROOT / "maps/campaign/island_c1.bsp"),
    ("island_c2", ROOT / "maps/campaign/island_c2.bsp"),
    ("island_c3", ROOT / "maps/campaign/island_c3.bsp"),
    ("wheat_c1", ROOT / "maps/campaign/wheat_c1.bsp"),
]

def sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest().upper()

def lumps(data: bytes):
    return [struct.unpack_from("<iii4s", data, 12 + i * 16) for i in range(64)]

def run_vrad(bsp: Path, mode: str, log: Path) -> int:
    with log.open("w", encoding="utf-8", errors="ignore") as f:
        p = subprocess.run(
            [str(VRAD), mode, "-final", "-game", str(GAME_DIR), str(bsp)],
            cwd=str(GAME_DIR), stdout=f, stderr=subprocess.STDOUT,
            timeout=900, creationflags=0x08000000,  # CREATE_NO_WINDOW
        )
    return p.returncode

def main() -> int:
    BACKUP.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    results = []
    for name, bsp in MAPS:
        print(f"\n== {name} ==", flush=True)
        before = bsp.read_bytes()
        shutil.copy2(bsp, BACKUP / f"{bsp.name}.before-quality.bsp")
        old_l = lumps(before)
        old_hashes = {i: sha1(before[old_l[i][0]:old_l[i][0] + old_l[i][1]]) for i in (0, 4, 24) if old_l[i][1]}
        t0 = time.time()
        ok = True
        for mode in ("-ldr", "-hdr"):
            log = BACKUP / f"{name}{mode.replace('-', '_')}_final.log"
            print(f"  vrad {mode} -final ...", flush=True)
            code = run_vrad(bsp, mode, log)
            print(f"  {mode} exit={code}", flush=True)
            if code != 0:
                ok = False
                break
        if not ok:
            bsp.write_bytes(before)
            print(f"  [FAIL] 已回滚 {name}", flush=True)
            results.append({"map": name, "ok": False, "seconds": round(time.time() - t0, 1)})
            continue
        after = bsp.read_bytes()
        new_l = lumps(after)
        same = {}
        for i, h in old_hashes.items():
            same[i] = sha1(after[new_l[i][0]:new_l[i][0] + new_l[i][1]]) == h
        entry = {
            "map": name, "ok": True, "seconds": round(time.time() - t0, 1),
            "bsp_before": len(before), "bsp_after": len(after),
            "ldr_before": old_l[8][1], "ldr_after": new_l[8][1],
            "hdr_before": old_l[53][1], "hdr_after": new_l[53][1],
            "wl_before": old_l[15][1], "wl_after": new_l[15][1],
            "hdr_wl_after": new_l[54][1],
            "entity_same": same.get(0), "pvs_same": same.get(4), "prop_same": same.get(24),
        }
        results.append(entry)
        print("  " + json.dumps(entry, ensure_ascii=False), flush=True)
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[WRITE] {OUT}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
