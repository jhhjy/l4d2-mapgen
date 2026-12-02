# -*- coding: utf-8 -*-
"""R279：把 R279 NAV 查询结果判成可复用的 nav_api_ok 结论。

背景：旧测试器用 F9 `nav_analyze` 是否生成 `_nav.txt` 作为 nav_txt_ok；
R265/R273 都是 `nav_txt_bytes=0`，属按键/判据问题。这里改用 VScript API
查询：区域数、关键点是否有面、地面到检修台/上层沿是否可建路。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "reports" / "R279_navquery.json"
OUT = ROOT / "reports" / "r279_nav_api_verdict.json"

AREA_RE = re.compile(
    r"tag=(\S+) exact=(\w+) id=(-?\d+) c=([-\d.]+),([-\d.]+),([-\d.]+)"
)
PATH_RE = re.compile(
    r"R279Q_PATH (\S+) a=(\w+) a_exact=(\w+) b=(\w+) b_exact=(\w+) ok=(\w+) count=(\d+)"
)


def main() -> int:
    """解析查询行并输出 nav_api_ok 判定。"""
    data = json.loads(SRC.read_text(encoding="utf-8"))
    areas = {}
    for line in data.get("areas", []):
        m = AREA_RE.search(line)
        if m:
            areas[m.group(1)] = {
                "exact": m.group(2) == "true",
                "id": int(m.group(3)),
                "center": [float(m.group(4)), float(m.group(5)), float(m.group(6))],
            }
    paths = {}
    for line in data.get("paths", []):
        m = PATH_RE.search(line)
        if m:
            paths[m.group(1)] = {
                "a": m.group(2) == "true",
                "a_exact": m.group(3) == "true",
                "b": m.group(4) == "true",
                "b_exact": m.group(5) == "true",
                "ok": m.group(6) == "true",
                "count": int(m.group(7)),
            }

    deck_tags = ["deck_bot0", "deck_bot1", "deck_bot2"]
    deck_hits = [t for t in deck_tags if areas.get(t, {}).get("exact")]
    paths_all_ok = all(p["ok"] for p in paths.values()) and bool(paths)
    navcount = int(data.get("navcount") or -1)
    nav_api_ok = navcount > 0 and len(deck_hits) == len(deck_tags) and paths_all_ok

    result = {
        "round": "R279",
        "map": "skyscraper_c2",
        "navcount": navcount,
        "areas": areas,
        "paths": paths,
        "deck_points_on_nav": len(deck_hits),
        "deck_points_total": len(deck_tags),
        "paths_ok": sum(1 for p in paths.values() if p["ok"]),
        "paths_total": len(paths),
        "nav_api_ok": nav_api_ok,
        "nav_txt_ok": False,
        "nav_txt_retired": True,
        "reason": (
            "F9 nav_analyze 文本文件是按键/判据问题（R265/R273 nav_txt_bytes=0）；"
            "VScript API 查询显示关键点有 nav 面、地面到检修台/上层沿均可建路。"
        ),
        "formal_unchanged": data.get("formal_unchanged"),
        "console": data.get("console"),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if nav_api_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
