# -*- coding: utf-8 -*-
"""逐个候选模型跑 vbsp -onlyprops，筛出能用于 prop_static 的碎石模型。"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vbsp.exe")
TMP = ROOT / "reports" / "compile_test"
SRC_VMF = ROOT / "maps" / "campaign" / "maze_alone.vmf"
SRC_BSP = ROOT / "maps" / "maze_alone.bsp"

CANDIDATES = [
    "models/props_debris/concrete_debris128pile001a.mdl",
    "models/props_debris/concrete_debris256pile001a.mdl",
    "models/props_debris/debris_brick01.mdl",
    "models/props_debris/debris_brick02.mdl",
    "models/props_foliage/urban_bush01.mdl",
    "models/props_foliage/urban_fern01.mdl",
    "models/props_foliage/weed_patch01.mdl",
]

TMP.mkdir(parents=True, exist_ok=True)
base = SRC_VMF.read_text(encoding="utf-8", errors="ignore")
old = "models/props_debris/concrete_chunk01a.mdl"

for cand in CANDIDATES:
    probe_vmf = TMP / "maze_probe.vmf"
    probe_bsp = TMP / "maze_probe.bsp"
    probe_vmf.write_text(base.replace(old, cand), encoding="utf-8")
    shutil.copy2(SRC_BSP, probe_bsp)
    log = TMP / "vbsp_probe.log"
    proc = subprocess.run(
        [str(VBSP), "-onlyprops", "-game", str(GAME), str(probe_vmf)],
        cwd=str(VBSP.parent), capture_output=True, text=True, encoding="utf-8", errors="ignore",
    )
    log.write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    errors = [l for l in (proc.stdout + proc.stderr).splitlines() if "Error" in l or "outside the map" in l]
    try:
        bsp = BSP(probe_bsp)
        count = len(bsp.props)
        models = sorted({p.model.split("/")[-1] for p in bsp.props})
    except Exception as e:
        count, models = -1, [repr(e)]
    print(f"{cand}: props={count} models={models} errors={errors[:2]}")
