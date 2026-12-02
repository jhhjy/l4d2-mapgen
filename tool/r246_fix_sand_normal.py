# -*- coding: utf-8 -*-
"""R246 修正：把误替换的 island_damp_n 恢复为 island_sand_n。

BSP 字符串表用的是 NUL 结尾精确替换，未受影响；只有 VMF 的 base material
替换按前缀误伤了法线贴图引用。这里按字节恢复，保持 VMF 长度。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "island_c2.vmf"
OUT = ROOT / "reports" / "r246_island_c2_normal_fix.json"
BAD = b"coord2map/island_damp_n"
GOOD = b"coord2map/island_sand_n"


def sha(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """恢复法线引用并校验基材质计数。"""
    data = VMF.read_bytes()
    bad_count = data.count(BAD)
    if bad_count <= 0:
        raise RuntimeError("没有 island_damp_n，可能已修过")
    fixed = data.replace(BAD, GOOD)
    if len(fixed) != len(data):
        raise RuntimeError("VMF 长度变化")
    VMF.write_bytes(fixed)

    audit = {
        "round": "R246",
        "map": "island_c2",
        "change": "误替换 island_sand_n -> island_damp_n 恢复",
        "bad_occurrences_fixed": bad_count,
        "island_sand_n_after": fixed.count(GOOD),
        "island_damp_n_after": fixed.count(BAD),
        "island_damp_base_after": fixed.count(b"coord2map/island_damp\x00"),
        "island_sand_base_after": fixed.count(b"coord2map/island_sand\x00"),
        "vmf": {
            "bytes": len(fixed),
            "sha_before": sha(data),
            "sha_after": sha(fixed),
            "size_unchanged": True,
        },
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
