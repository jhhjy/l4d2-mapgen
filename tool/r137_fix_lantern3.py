# -*- coding: utf-8 -*-
"""R137 第三次修正：增强油灯光晕，让暖光在暗甲板上可读。

只做等长字段替换：上移光晕、放大 sprite、提高 renderamt 与动态灯亮度/距离。
不改灯体、几何或 lump offset。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c1.bsp"
OUT = ROOT / "reports" / "r137_island_c1_lantern_glow_boost.json"

REPLACEMENTS = {
    b'"origin" "2752.00 -385.00 748.00"': b'"origin" "2752.00 -385.00 758.00"',
    b'"rendercolor" "255 168 80"': b'"rendercolor" "255 140 50"',
    b'"renderamt" "180"': b'"renderamt" "255"',
    b'"scale" "0.45"': b'"scale" "0.80"',
    b'"brightness" "3"': b'"brightness" "5"',
    b'"distance" "300"': b'"distance" "360"',
}


def sha(data: bytes) -> str:
    """SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> None:
    """等长替换并校验每个目标只出现一次。"""
    raw = BSP.read_bytes()
    final = raw
    for old, new in REPLACEMENTS.items():
        assert len(old) == len(new), (old, new)
        assert final.count(old) == 1, (old, final.count(old))
        final = final.replace(old, new)
    assert len(final) == len(raw)
    BSP.write_bytes(final)
    result = {
        "round": "R137",
        "map": "island_c1",
        "change": "lantern glow sprite raised/enlarged and dynamic light boosted",
        "bytes": len(final),
        "sha_before": sha(raw),
        "sha_after": sha(final),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
