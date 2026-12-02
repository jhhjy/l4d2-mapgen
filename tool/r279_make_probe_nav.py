# -*- coding: utf-8 -*-
"""R279：从正式 skyscraper_c2.nav 复制探针 NAV，只对齐 BSP 头长度。

正式 NAV 的拓扑完全不动，只把 v16 头偏移 12 的 bsp_size 改成探针 BSP 大小；
正式 VMF/BSP/NAV 只读，不写回。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FORMAL_NAV = ROOT / "maps" / "campaign" / "skyscraper_c2.nav"
PROBE_BSP = ROOT / "maps" / "_R279_c2_navprobe.bsp"
PROBE_NAV = ROOT / "maps" / "_R279_c2_navprobe.nav"
OUT = ROOT / "reports" / "r279_probe_nav.json"


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """复制 NAV 并仅改头长度，输出字节级审计。"""
    src = FORMAL_NAV.read_bytes()
    bsp_size = PROBE_BSP.stat().st_size
    before = bytearray(src)
    after = bytearray(src)

    # v16 NAV 头：offset 12 是 4 字节 BSP 文件长度；其余字节保持原样。
    old_size = struct.unpack_from("<I", before, 12)[0]
    struct.pack_into("<I", after, 12, bsp_size)
    changed = [i for i in range(len(before)) if before[i] != after[i]]
    if len(changed) > 4 or any(i < 12 or i > 15 for i in changed):
        raise RuntimeError(f"NAV 头出现非头部字节变化：{changed}")

    PROBE_NAV.write_bytes(after)
    result = {
        "round": "R279",
        "formal_nav_bytes": len(src),
        "formal_nav_sha256": sha(src),
        "probe_bsp_bytes": bsp_size,
        "probe_nav_bytes": len(after),
        "probe_nav_sha256": sha(after),
        "old_header_bsp_size": old_size,
        "new_header_bsp_size": bsp_size,
        "changed_offsets": changed,
        "changed_count": len(changed),
        "only_header_changed": all(12 <= i <= 15 for i in changed),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
