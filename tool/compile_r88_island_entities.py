# -*- coding: utf-8 -*-
"""R88：海岛三图 -onlyents 增量编译，保留旧 HDR/PVS。

只更新实体 lump（新增 prop_dynamic），不跑 vrad，避免整图重烘焙。
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = GAME.parent / "bin" / "vbsp.exe"
OUT = ROOT / "reports" / "compile_test" / "r88_compile"

NAMES = ["island_c1", "island_c2", "island_c3"]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    results = []
    for name in NAMES:
        work = OUT / name
        if work.exists():
            shutil.rmtree(work)
        work.mkdir(parents=True)
        vmf = CAMPAIGN / f"{name}.vmf"
        bsp = CAMPAIGN / f"{name}.bsp"
        tmp_vmf = work / f"{name}.vmf"
        tmp_bsp = work / f"{name}.bsp"
        shutil.copy2(vmf, tmp_vmf)
        shutil.copy2(bsp, tmp_bsp)

        before = BSP(str(tmp_bsp))
        hdr0 = len(before.lumps[BSP_LUMPS.LIGHTING_HDR].data)
        vis0 = len(before.lumps[BSP_LUMPS.VISIBILITY].data)
        ents0 = len(before.ents.entities)

        p = subprocess.run(
            [str(VBSP), "-onlyents", "-game", str(GAME), str(tmp_vmf)],
            cwd=str(VBSP.parent), capture_output=True, text=True,
            encoding="utf-8", errors="ignore",
        )
        (work / "vbsp_onlyents.log").write_text(p.stdout + "\n" + p.stderr, encoding="utf-8")
        if p.returncode != 0 or not tmp_bsp.exists():
            results.append({"map": name, "status": "vbsp_failed", "return": p.returncode,
                            "log": str(work / "vbsp_onlyents.log")})
            print(name, "FAILED", p.returncode, flush=True)
            continue

        after = BSP(str(tmp_bsp))
        hdr1 = len(after.lumps[BSP_LUMPS.LIGHTING_HDR].data)
        vis1 = len(after.lumps[BSP_LUMPS.VISIBILITY].data)
        ents1 = len(after.ents.entities)
        if hdr1 == 0 or vis1 == 0:
            results.append({"map": name, "status": "lump_missing", "hdr": hdr1, "vis": vis1})
            print(name, "LUMP_MISSING", hdr1, vis1, flush=True)
            continue
        if hdr1 != hdr0 or vis1 != vis0:
            results.append({"map": name, "status": "lump_changed", "hdr": [hdr0, hdr1], "vis": [vis0, vis1]})
            print(name, "LUMP_CHANGED", hdr0, hdr1, vis0, vis1, flush=True)
            continue

        shutil.copy2(tmp_bsp, bsp)
        shutil.copy2(tmp_bsp, GAME / "maps" / f"{name}.bsp")
        result = {
            "map": name, "status": "ok", "size": tmp_bsp.stat().st_size,
            "entities": [ents0, ents1], "hdr": hdr1, "vis": vis1,
            "log": str(work / "vbsp_onlyents.log"),
        }
        results.append(result)
        print(name, "OK", f"entities {ents0}->{ents1}", "size", tmp_bsp.stat().st_size, flush=True)

    out = ROOT / "reports" / "compile_test" / "r88_compile.json"
    out.write_text(json.dumps({
        "round": 88, "maps": results,
        "ok": sum(1 for r in results if r["status"] == "ok"),
        "failed": sum(1 for r in results if r["status"] != "ok"),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("SUMMARY", sum(1 for r in results if r["status"] == "ok"), flush=True)


if __name__ == "__main__":
    main()
