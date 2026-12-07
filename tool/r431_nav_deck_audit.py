# -*- coding: utf-8 -*-
"""R431：解析 nav_analyze 文本，审 maze_alone 新台地/梯段的 NAV 覆盖（只读）。

判据（对应批次卡 M3-01 第 ③ 条）：
- 台面（z≈96、bbox 1792..2560 × 1536..2304）必须有 NAV 面；
- 台面 NAV 重心 x 跨度（近似净宽）≥ 96；
- 梯段（y 1312..1536 / 2304..2528）各高度层都要有面，且每层至少 1 条连接；
- 梯脚（z<4）与台面（z>88）之间不得出现「空层」。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
TXT = ROOT / "reports" / "r431_maze_alone_nav.txt"
OUT = ROOT / "reports" / "r431_nav_deck_audit.json"

AREA_RE = re.compile(
    r"Center Position:\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*),\s*(-?\d+\.?\d*)\s*"
    r"North Connection Count:\s*(\d+)\s*"
    r"East Connection Count:\s*(\d+)\s*"
    r"South Connection Count:\s*(\d+)\s*"
    r"West Connection Count:\s*(\d+)\s*"
    r"Up Ladder Count:\s*(\d+)\s*"
    r"Down Ladder Count:\s*(\d+)\s*"
    r"Base Attribute Flags:\s*(0x[0-9A-Fa-f]+)"
)

DECK = (1792.0, 1536.0, 2560.0, 2304.0)
STAIR_S = (1792.0, 1312.0, 2560.0, 1536.0)
STAIR_N = (1792.0, 2304.0, 2560.0, 2528.0)


def in_box(a, b) -> bool:
    return b[0] <= a["x"] <= b[2] and b[1] <= a["y"] <= b[3]


def main() -> None:
    text = TXT.read_text(encoding="utf-8", errors="ignore")
    areas = []
    for m in AREA_RE.finditer(text):
        x, y, z = float(m.group(1)), float(m.group(2)), float(m.group(3))
        conn = [int(m.group(4)), int(m.group(5)), int(m.group(6)), int(m.group(7))]
        areas.append({
            "x": x, "y": y, "z": z,
            "conn": conn,
            "ladders": int(m.group(8)) + int(m.group(9)),
            "flags": m.group(10),
        })

    deck = [a for a in areas if in_box(a, DECK) and 80 <= a["z"] <= 110]
    foot_s = [a for a in areas if in_box(a, STAIR_S) and a["z"] < 4]
    foot_n = [a for a in areas if in_box(a, STAIR_N) and a["z"] < 4]
    stairs = [a for a in areas if (in_box(a, STAIR_S) or in_box(a, STAIR_N)) and 4 <= a["z"] < 92]

    deck_xs = [a["x"] for a in deck] or [0.0]
    deck_ys = [a["y"] for a in deck] or [0.0]
    # 梯段按 12 的层高归并，检查 12..84 八层是否都有面
    levels = sorted({int(round(a["z"] / 12.0) * 12) for a in stairs})
    covered = [lv for lv in range(12, 97, 12) if lv in levels]
    # 每层是否至少一个面带连接
    level_conn = {}
    for lv in range(12, 97, 12):
        layer = [a for a in stairs if abs(a["z"] - lv) <= 3]
        level_conn[lv] = {
            "areas": len(layer),
            "with_conn": sum(1 for a in layer if sum(a["conn"]) > 0),
        }

    res = {
        "txt": str(TXT),
        "areas_total": len(areas),
        "deck": {
            "count": len(deck),
            "x_span": round(max(deck_xs) - min(deck_xs), 1) if deck else 0,
            "y_span": round(max(deck_ys) - min(deck_ys), 1) if deck else 0,
            "with_conn": sum(1 for a in deck if sum(a["conn"]) > 0),
        },
        "foot": {"south": len(foot_s), "north": len(foot_n)},
        "stairs": {
            "count": len(stairs),
            "levels_covered": covered,
            "levels_missing": [lv for lv in range(12, 97, 12) if lv not in covered],
            "level_detail": level_conn,
        },
        "checks": {
            "deck_has_nav": len(deck) > 0,
            "deck_width_ge_96": (max(deck_xs) - min(deck_xs)) >= 96 if len(deck) > 1 else False,
            "stairs_all_levels": len(covered) == 8,
            "every_level_connected": all(v["with_conn"] >= 1 for v in level_conn.values()),
            "foot_has_nav": len(foot_s) > 0 and len(foot_n) > 0,
        },
    }
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res["checks"], ensure_ascii=False))
    print("AREAS=", len(areas), "DECK=", res["deck"], "FOOT=", res["foot"])
    print("LEVELS=", covered, "MISSING=", res["stairs"]["levels_missing"])
    print("DETAIL=", json.dumps(level_conn, ensure_ascii=False))


if __name__ == "__main__":
    main()
