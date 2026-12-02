# -*- coding: utf-8 -*-
"""R166：把围栏底面从 539.25 降到路肩真实地面 519.25。"""
from __future__ import annotations

import hashlib
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "wheat_c2.bsp"
VMF = ROOT / "maps" / "campaign" / "wheat_c2.vmf"
OLD = '"origin" "6620.00 6202.00 539.25"'
NEW = '"origin" "6620.00 6202.00 519.25"'


def main() -> None:
    """原位修改 ENT，不改变长度，不移动 lump。"""
    raw = BSP.read_bytes()
    off, length = struct.unpack_from("<ii", raw, 12)
    ent = raw[off:off + length]
    if ent.count(OLD.encode()) != 1:
        raise SystemExit("BSP 中旧高度不唯一")
    raw = raw[:off] + ent.replace(OLD.encode(), NEW.encode(), 1) + raw[off + length:]
    BSP.write_bytes(raw)
    text = VMF.read_text(encoding="utf-8")
    if text.count(OLD) != 1:
        raise SystemExit("VMF 中旧高度不唯一")
    VMF.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    print({"bsp_bytes": BSP.stat().st_size, "bsp_sha": hashlib.sha256(BSP.read_bytes()).hexdigest().upper(),
           "vmf_sha": hashlib.sha256(VMF.read_bytes()).hexdigest().upper()})


if __name__ == "__main__":
    main()
