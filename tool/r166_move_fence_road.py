# -*- coding: utf-8 -*-
"""R166 修正：把麦田围栏从错误的田内落点移到土路北缘。

依据实拍 r166_wheat_c2_walk2.png：玩家在 6668,6199 看见土路沿东西向，
路北是麦墙；原先按 VMF 局部坐标推出来的 6666,6327 实际在麦田深处。
本脚本只改 VMF 中的 origin/angles，并向 BSP 末尾追加一份修正后的 ENT，
保留旧 ENT 作为历史段，不移动任何既有 lump。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "wheat_c2.bsp"
VMF = ROOT / "maps" / "campaign" / "wheat_c2.vmf"
OUT = ROOT / "reports" / "r166b_wheat_c2_fence_road.json"
LH = 12
ENT = 0
OLD_ORIGIN = '"origin" "6666.70 6327.30 521.25"'
OLD_ANGLES = '"angles" "0.0 -45.0 0.0"'
NEW_ORIGIN = '"origin" "6620.00 6202.00 539.25"'
NEW_ANGLES = '"angles" "0.0 90.0 0.0"'


def sha256(path: Path) -> str:
    """计算文件 SHA256。"""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main() -> None:
    """修正 VMF 并追加 BSP ENT。"""
    raw = BSP.read_bytes()
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    text = raw[ent_off:ent_off + ent_len].decode("utf-8", "replace")
    if text.count(OLD_ORIGIN) != 1 or text.count(OLD_ANGLES) != 1:
        raise SystemExit("当前 BSP 中找不到唯一旧围栏 origin/angles，停止")
    text = text.replace(OLD_ORIGIN, NEW_ORIGIN, 1).replace(OLD_ANGLES, NEW_ANGLES, 1)
    new_ent = text.encode("utf-8").rstrip(b"\x00 \r\n") + b"\n"
    if len(new_ent) % 4:
        new_ent += b"\n" * (4 - len(new_ent) % 4)
    new_off = len(raw)
    if new_off % 4:
        raw += b"\x00" * (4 - new_off % 4)
        new_off = len(raw)
    body = raw + new_ent
    header = bytearray(raw[:LH + 64 * 16])
    struct.pack_into("<iiii", header, LH + ENT * 16, new_off, len(new_ent), h[ENT][2], h[ENT][3])
    final = bytes(header) + body[LH + 64 * 16:]
    BSP.write_bytes(final)

    vmf = VMF.read_text(encoding="utf-8")
    if vmf.count(OLD_ORIGIN) != 1 or vmf.count(OLD_ANGLES) != 1:
        raise SystemExit("当前 VMF 中找不到唯一旧围栏 origin/angles，停止")
    vmf = vmf.replace(OLD_ORIGIN, NEW_ORIGIN, 1).replace(OLD_ANGLES, NEW_ANGLES, 1)
    VMF.write_text(vmf, encoding="utf-8")

    result = {
        "action": "move fence to road north edge",
        "reason_evidence": "reports/r166_wheat_c2_walk2.png pos 6668.87 6199.86 581.12, road along east-west",
        "new_origin": "6620.00 6202.00 539.25",
        "new_angles": "0.0 90.0 0.0",
        "bsp_bytes": BSP.stat().st_size,
        "bsp_sha256": sha256(BSP),
        "vmf_bytes": VMF.stat().st_size,
        "vmf_sha256": sha256(VMF),
        "ent_append_offset": new_off,
        "ent_append_len": len(new_ent),
        "old_ent_retained": True,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
