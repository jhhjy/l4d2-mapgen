# -*- coding: utf-8 -*-
"""第68轮：对迷宫 c2/c3、地铁三图做 vbsp -onlyprops 抽检。"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from collections import Counter

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
TMP = ROOT / "reports" / "compile_test"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vbsp.exe")

TARGETS = [
    ("maze_c2", MAPS / "maze_c2.bsp"),
    ("maze_c3", MAPS / "maze_c3.bsp"),
    ("metro_c1", CAMPAIGN / "metro_c1.bsp"),
    ("metro_c2", CAMPAIGN / "metro_c2.bsp"),
    ("metro_c3", CAMPAIGN / "metro_c3.bsp"),
]

TMP.mkdir(parents=True, exist_ok=True)
for name, src_bsp in TARGETS:
    probe_vmf = TMP / f"{name}_probe.vmf"
    probe_bsp = TMP / f"{name}_probe.bsp"
    shutil.copy2(CAMPAIGN / f"{name}.vmf", probe_vmf)
    shutil.copy2(src_bsp, probe_bsp)
    before = BSP(src_bsp)
    before_count = len(before.props)
    proc = subprocess.run(
        [str(VBSP), "-onlyprops", "-game", str(GAME), str(probe_vmf.resolve())],
        cwd=str(VBSP.parent), capture_output=True, text=True, encoding="utf-8", errors="ignore",
    )
    log = TMP / f"vbsp_{name}_r68.log"
    log.write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    errs = [l for l in (proc.stdout + proc.stderr).splitlines() if "Error" in l or "outside the map" in l]
    after = BSP(probe_bsp)
    after_counter = Counter(p.model.split("/")[-1] for p in after.props)
    print(f"{name}: before={before_count} after={len(after.props)} models={dict(after_counter)} errors={errs[:2]}")
