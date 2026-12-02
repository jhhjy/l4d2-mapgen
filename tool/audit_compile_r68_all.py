# -*- coding: utf-8 -*-
"""第68轮：15 图全量 vbsp -onlyprops 审计，输出差异与错误。"""
from __future__ import annotations

import json
import shutil
import subprocess
from collections import Counter
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
TMP = ROOT / "reports" / "compile_test" / "r68_all"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vbsp.exe")

NAMES = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]

TMP.mkdir(parents=True, exist_ok=True)
results = []
for name in NAMES:
    src_bsp = (CAMPAIGN / f"{name}.bsp") if (CAMPAIGN / f"{name}.bsp").exists() else (MAPS / f"{name}.bsp")
    probe_vmf = TMP / f"{name}.vmf"
    probe_bsp = TMP / f"{name}.bsp"
    shutil.copy2(CAMPAIGN / f"{name}.vmf", probe_vmf)
    shutil.copy2(src_bsp, probe_bsp)
    before = BSP(src_bsp)
    before_counter = Counter(p.model for p in before.props)
    proc = subprocess.run(
        [str(VBSP), "-onlyprops", "-game", str(GAME), str(probe_vmf.resolve())],
        cwd=str(VBSP.parent), capture_output=True, text=True, encoding="utf-8", errors="ignore",
    )
    log = TMP / f"{name}.log"
    log.write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    errs = [l.strip() for l in (proc.stdout + proc.stderr).splitlines()
            if l.strip().startswith("Error") or "outside the map" in l]
    after = BSP(probe_bsp)
    after_counter = Counter(p.model for p in after.props)
    rec = {
        "map": name,
        "before": len(before.props),
        "after": len(after.props),
        "before_models": dict(before_counter),
        "after_models": dict(after_counter),
        "only_before": dict(before_counter - after_counter),
        "only_after": dict(after_counter - before_counter),
        "errors": errs,
        "log": str(log.relative_to(ROOT)),
    }
    results.append(rec)
    print(f"{name}: before={rec['before']} after={rec['after']} only_before={rec['only_before']} errors={errs[:2]}")

(ROOT / "reports" / "compile_test" / "r68_audit.json").write_text(
    json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print("WROTE reports/compile_test/r68_audit.json")
