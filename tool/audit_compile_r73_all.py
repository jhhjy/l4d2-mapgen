# -*- coding: utf-8 -*-
"""第73轮：15 图静态道具全量复核。

对每张图执行 vbsp -onlyprops，比较：
1. 源 BSP 静态道具数；
2. VMF 静态道具数；
3. 重编后 BSP 静态道具数。

只写临时目录，不回写正式地图。
"""
from __future__ import annotations

import json
import shutil
import subprocess
from collections import Counter
from pathlib import Path

from srctools import keyvalues
from srctools.bsp import BSP
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
TMP = ROOT / "reports" / "compile_test" / "r73_all"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VBSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vbsp.exe")

NAMES = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]


def vmf_prop_count(path: Path) -> int:
    """读取 VMF 里 prop_static 实体数量。"""
    text = path.read_text(encoding="utf-8", errors="ignore")
    vmf = VMF.parse(keyvalues.Keyvalues.parse(text, filename=path.name))
    return sum(1 for ent in vmf.entities if ent["classname"] == "prop_static")


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    results = []
    for name in NAMES:
        src_vmf = CAMPAIGN / f"{name}.vmf"
        src_bsp = CAMPAIGN / f"{name}.bsp"
        if not src_bsp.exists():
            src_bsp = MAPS / f"{name}.bsp"
        if not src_vmf.exists() or not src_bsp.exists():
            results.append({"map": name, "error": "missing_vmf_or_bsp"})
            print(f"{name}: missing")
            continue

        probe_vmf = TMP / f"{name}.vmf"
        probe_bsp = TMP / f"{name}.bsp"
        shutil.copy2(src_vmf, probe_vmf)
        shutil.copy2(src_bsp, probe_bsp)

        before = BSP(src_bsp)
        before_counter = Counter(prop.model for prop in before.props)
        vmf_count = vmf_prop_count(src_vmf)

        proc = subprocess.run(
            [str(VBSP), "-onlyprops", "-game", str(GAME), str(probe_vmf.resolve())],
            cwd=str(VBSP.parent), capture_output=True, text=True,
            encoding="utf-8", errors="ignore",
        )
        log = TMP / f"{name}.log"
        log.write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
        errs = [
            line.strip()
            for line in (proc.stdout + proc.stderr).splitlines()
            if line.strip().startswith("Error") or "outside the map" in line
        ]

        after = BSP(probe_bsp)
        after_counter = Counter(prop.model for prop in after.props)
        result = {
            "map": name,
            "vmf_props": vmf_count,
            "before_props": len(before.props),
            "after_props": len(after.props),
            "before_models": dict(before_counter),
            "after_models": dict(after_counter),
            "only_before": dict(before_counter - after_counter),
            "only_after": dict(after_counter - before_counter),
            "mismatch": not (vmf_count == len(after.props) == len(before.props)),
            "errors": errs,
            "vbsp_return": proc.returncode,
            "log": str(log.relative_to(ROOT)),
        }
        results.append(result)
        print(
            f"{name}: vmf={vmf_count} before={len(before.props)} "
            f"after={len(after.props)} mismatch={result['mismatch']} errors={len(errs)}"
        )

    total = sum(rec.get("after_props", 0) for rec in results)
    out = {
        "round": 73,
        "maps": results,
        "map_count": len(results),
        "mismatch_count": sum(1 for rec in results if rec.get("mismatch")),
        "total_props": total,
    }
    path = ROOT / "reports" / "compile_test" / "r73_audit.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"WROTE {path.relative_to(ROOT)} total={total}")


if __name__ == "__main__":
    main()
