# -*- coding: utf-8 -*-
"""
r517_rebuild39_audit.py —— 批39 只读复核（不再调 studiomdl，避免第二次重编译）。

读取已落盘的 SMD/QC/日志/产物，汇总九变体交付表：
ERROR/WARNING 数、双校验结果、代理三角数、四件套字节、改序前后 SMD 对照。
"""
from __future__ import annotations

import difflib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r517_smd_writer as W  # noqa: E402
import r517_veg_writer as VG  # noqa: E402

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
DELIV_MDL = WS / "assets" / "models" / "vegetation"
GAME_MDL = W.L4D_GAME / "models" / "props_r517_veg"
OLD_SMD = Path(r"D:\r517_staging\rebuild39_snapshot\old_smd")
FAMILY_CAP = {"grass": 40, "shrub": 80, "tree": 150}


def validate_smd(path: Path) -> dict:
    res = {}
    try:
        from valvesmd import Smd
        Smd(str(path))
        res["valvesmd"] = "OK"
    except Exception as exc:  # noqa: BLE001
        res["valvesmd"] = f"FAIL {type(exc).__name__}: {exc}"
    try:
        from srctools.smd import Mesh
        Mesh.parse_smd(path.read_bytes().splitlines())
        res["srctools"] = "OK"
    except Exception as exc:  # noqa: BLE001
        res["srctools"] = f"FAIL {type(exc).__name__}: {exc}"
    return res


def proxy_tri_count(phys: Path) -> int:
    # 材质块数 == 三角数（每三角前写一个材质头）
    return sum(1 for ln in phys.read_text(encoding="utf-8", errors="ignore").splitlines()
               if ln.startswith("r517_"))


def diff_vs_old(old_name: str, new_path: Path) -> dict:
    old = OLD_SMD / old_name
    if not old.exists():
        return {"note": "无旧快照"}
    old_lines = old.read_text(encoding="utf-8", errors="ignore").splitlines()
    new_lines = new_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    ud = list(difflib.unified_diff(old_lines, new_lines, lineterm="", n=0))
    changed = [ln for ln in ud if ln.startswith(("-", "+")) and not ln.startswith(("---", "+++", "@@"))]
    return {
        "old_bytes": old.stat().st_size,
        "new_bytes": new_path.stat().st_size,
        "changed_lines": len(changed),
        "head_unchanged": old_lines[:8] == new_lines[:8],
    }


def main() -> int:
    rows = []
    for name, family, seed, scheme, material in VG.VARIANTS:
        stage = VG.STAGING / name
        log_path = stage / f"{name}_build.log"
        log_text = log_path.read_text(encoding="utf-8", errors="ignore") if log_path.exists() else ""
        errs = [ln for ln in log_text.splitlines() if ln.strip().lower().startswith("error")]
        warns = [ln for ln in log_text.splitlines() if ln.strip().lower().startswith("warning")]

        smd_path = stage / f"{name}.smd"
        lod1_path = stage / f"{name}_lod1.smd"
        phys_path = stage / f"{name}_phys.smd"

        val = {"body": validate_smd(smd_path)}
        if lod1_path.exists():
            val["lod1"] = validate_smd(lod1_path)

        products = {}
        for ext in (".mdl", ".vvd", ".dx90.vtx", ".phy"):
            p = GAME_MDL / f"{name}{ext}"
            products[ext] = p.stat().st_size if p.exists() else 0
        copied = {}
        for ext in (".mdl", ".vvd", ".dx90.vtx", ".phy"):
            d = DELIV_MDL / f"{name}{ext}"
            copied[ext] = d.stat().st_size if d.exists() else 0

        row = {
            "name": name,
            "family": family,
            "errors": len(errs),
            "warnings": len(warns),
            "validate": val,
            "proxy_triangles": proxy_tri_count(phys_path) if phys_path.exists() else 0,
            "proxy_cap": FAMILY_CAP[family],
            "proxy_cap_ok": (proxy_tri_count(phys_path) if phys_path.exists() else 0) <= FAMILY_CAP[family],
            "game_products": products,
            "delivery_copied": copied,
            "diff_body": diff_vs_old(f"{name}.smd", smd_path),
        }
        if lod1_path.exists():
            row["diff_lod1"] = diff_vs_old(f"{name}_lod1.smd", lod1_path)
        rows.append(row)

    out = WS / "reports" / "r517_asset_rebuild39_table.json"
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
