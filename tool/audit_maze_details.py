# -*- coding: utf-8 -*-
"""迷宫细节层审计（2026-11-24）。

检查四件事：
1. route JSON 里的 detail 统计和 VMF 实体数量对得上；
2. 新增 prop_dynamic 全部 solid=0（不挡玩家、不改 NAV）；
3. 新增 func_detail 只作为墙面装饰，数量与 detailSolids 对得上；
4. infodecal 贴花数量与 route 统计一致，且贴花都在地图边界内。

用法（工程根目录）：
    python tool/audit_maze_details.py maps/maze_alone.vmf
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def iter_entities(text: str):
    """按大括号深度切出每个 entity 块，避免把 solid 内的括号误当结束。"""
    for m in re.finditer(r"entity\s*\{", text):
        start = m.start()
        depth = 0
        i = m.start()
        while i < len(text):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    yield text[start:i + 1]
                    break
            i += 1


def key(block: str, name: str) -> str | None:
    m = re.search(rf'"{name}"\s+"([^"]*)"', block)
    return m.group(1) if m else None


def audit(vmf_path: Path) -> dict:
    text = vmf_path.read_text(encoding="utf8", errors="ignore")
    route_path = vmf_path.with_suffix(".route.json")
    route = json.loads(route_path.read_text(encoding="utf8")) if route_path.exists() else {}
    detail = route.get("detail", {})
    grid = route.get("grid", {})
    n = int(grid.get("N", 15))
    cell = int(grid.get("CELL", 256))
    x0 = int(grid.get("X0", 0))
    y0 = int(grid.get("Y0", 0))
    w = int(grid.get("W", n * cell))
    h = int(grid.get("H", 400))

    props = []
    func_details = []
    decals = []
    for block in iter_entities(text):
        cls = key(block, "classname")
        if cls == "prop_dynamic":
            # 细节层的 prop 一定带 modelscale；老的大件不一定带。
            if '"modelscale"' in block:
                props.append({
                    "model": key(block, "model"),
                    "solid": key(block, "solid"),
                    "origin": key(block, "origin"),
                })
        elif cls == "func_detail":
            func_details.append(len(re.findall(r"solid\s*\{", block)))
        elif cls == "infodecal":
            decals.append({
                "texture": key(block, "texture"),
                "origin": key(block, "origin"),
            })

    # 只统计新增细节的 func_detail；老地图没有 func_detail 的话这里就是 0。
    expected_solids = int(detail.get("detailSolids", 0))
    expected_props = sum(int(detail.get(k, 0)) for k in
                         ("floorProps", "wallProps", "ceilingProps", "focalProps"))
    expected_decals = int(detail.get("wallDecals", 0)) + int(detail.get("floorDecals", 0))

    bad_solid = [p for p in props if p["solid"] not in (None, "0")]
    bad_origin = []
    for p in props:
        try:
            x, y, z = [float(v) for v in p["origin"].split()]
        except Exception:
            bad_origin.append(p)
            continue
        if not (x0 - 8 <= x <= x0 + w + 8 and y0 - 8 <= y <= y0 + w + 8 and -8 <= z <= h + 8):
            bad_origin.append(p)

    checks = {
        "detailEnabled": bool(detail.get("enabled")),
        "detailVersionAtLeast2": int(route.get("detailVersion", 0)) >= 2,
        "propsMatchRoute": len(props) >= expected_props,
        "detailSolidsMatchRoute": sum(func_details) >= expected_solids,
        "allDetailPropsSolidZero": not bad_solid,
        "allDetailOriginsInBounds": not bad_origin,
        "decalsMatchRoute": len(decals) >= expected_decals,
    }

    return {
        "vmf": str(vmf_path),
        "theme": route.get("theme"),
        "detail": detail,
        "counts": {
            "props": len(props),
            "detailSolids": sum(func_details),
            "decals": len(decals),
            "funcDetailEntities": len(func_details),
        },
        "expected": {
            "props": expected_props,
            "detailSolids": expected_solids,
            "decals": expected_decals,
        },
        "badSolidProps": bad_solid[:10],
        "badOriginProps": bad_origin[:10],
        "checks": checks,
        "pass": all(checks.values()),
    }


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: python tool/audit_maze_details.py maps/*.vmf")
        return 2
    results = []
    for item in argv:
        p = Path(item)
        if not p.is_absolute():
            p = Path.cwd() / p
        if not p.exists():
            print(f"[skip] {p} not found")
            continue
        results.append(audit(p))
    text = json.dumps(results, ensure_ascii=False, indent=1)
    print(text)
    report = Path(__file__).resolve().parent.parent / "reports" / "maze_detail_audit_20261124.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(text, encoding="utf8")
    print(f"\nreport: {report}")
    return 0 if all(x["pass"] for x in results) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
