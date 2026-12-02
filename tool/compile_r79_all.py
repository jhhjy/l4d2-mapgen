# -*- coding: utf-8 -*-
"""第79轮：15 图 -onlyents 增量编译，保留 HDR/PVS。"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = GAME.parent / "bin" / "vbsp.exe"
WORK = ROOT / "reports" / "compile_test" / "r79_all"

NAMES = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]


def src(name: str, ext: str) -> Path:
    p = CAMPAIGN / f"{name}{ext}"
    return p if p.exists() else MAPS / f"{name}{ext}"


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    results = []
    for name in NAMES:
        work = WORK / name
        if work.exists():
            shutil.rmtree(work)
        work.mkdir(parents=True)
        vmf = src(name, ".vmf")
        bsp = src(name, ".bsp")
        temp_vmf = work / f"{name}.vmf"
        temp_bsp = work / f"{name}.bsp"
        shutil.copy2(vmf, temp_vmf)
        shutil.copy2(bsp, temp_bsp)
        before = temp_bsp.stat().st_size
        p = subprocess.run(
            [str(VBSP), "-onlyents", "-game", str(GAME), str(temp_vmf)],
            cwd=str(VBSP.parent), capture_output=True, text=True,
        )
        (work / "vbsp_onlyents.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
        if p.returncode != 0 or not temp_bsp.exists():
            results.append({
                "map": name, "status": "vbsp_failed",
                "return": p.returncode,
                "output": (p.stdout + p.stderr)[-1000:],
            })
            print(name, "FAILED", p.returncode, flush=True)
            continue
        shutil.copy2(temp_bsp, bsp)
        shutil.copy2(temp_bsp, GAME / "maps" / f"{name}.bsp")
        b = BSP(temp_bsp)
        ents = b.ents.entities
        shadows = sum(1 for e in ents if e["classname"] == "shadow_control")
        hdr = len(b.lumps[BSP_LUMPS.LIGHTING_HDR].data)
        vis = len(b.lumps[BSP_LUMPS.VISIBILITY].data)
        results.append({
            "map": name, "status": "ok",
            "before": before, "after": temp_bsp.stat().st_size,
            "delta": temp_bsp.stat().st_size - before,
            "hdr_len": hdr, "vis_len": vis, "shadow": shadows,
        })
        print(name, "OK", temp_bsp.stat().st_size, "hdr", hdr, "pvs", vis, "shadow", shadows, flush=True)

    out = {
        "round": 79,
        "maps": results,
        "ok": sum(1 for r in results if r["status"] == "ok"),
        "failed": sum(1 for r in results if r["status"] != "ok"),
    }
    (ROOT / "reports" / "compile_test" / "r79_compile.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("SUMMARY", out["ok"], out["failed"], flush=True)


if __name__ == "__main__":
    main()
