# -*- coding: utf-8 -*-
"""R137 第二次修正：油灯落到甲板地面，避免被画面上缘裁掉。

油灯从托盘顶面（744.79）降到甲板顶面（732.00），并移到托盘左前外侧，
让默认 49° 俯视能完整看到灯体与暖光。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c1.bsp"
OUT = ROOT / "reports" / "r137_island_c1_lantern_floor_fix.json"

REPLACEMENTS = {
    b'"origin" "2682.00 -365.00 744.79"': b'"origin" "2752.00 -385.00 732.00"',
    b'"origin" "2682.00 -365.00 760.00"': b'"origin" "2752.00 -385.00 748.00"',
    b'"origin" "2682.00 -365.00 758.00"': b'"origin" "2752.00 -385.00 746.00"',
    b'"brightness" "2"': b'"brightness" "3"',
    b'"distance" "280"': b'"distance" "300"',
    b'"renderamt" "160"': b'"renderamt" "180"',
    b'"scale" "0.30"': b'"scale" "0.45"',
}


def sha(data: bytes) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> None:
    """只替换等长字符串，不改任何 lump offset。"""
    raw = BSP.read_bytes()
    final = raw
    for old, new in REPLACEMENTS.items():
        assert len(old) == len(new), (old, new)
        count = final.count(old)
        assert count == 1, (old, count)
        final = final.replace(old, new)
    assert len(final) == len(raw)
    BSP.write_bytes(final)
    result = {
        "round": "R137",
        "map": "island_c1",
        "change": "lantern to deck floor front-left of pallet + light boost",
        "bytes": len(final),
        "sha_before": sha(raw),
        "sha_after": sha(final),
        "replacements": [old.decode() for old in REPLACEMENTS],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
