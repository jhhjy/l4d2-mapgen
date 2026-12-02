# -*- coding: utf-8 -*-
"""R166：生成只用于实拍的临时 BSP，把出生点挪到路肩机位。

不覆盖最终 BSP；只复制到游戏 loose，实拍后还原游戏目录。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "wheat_c2.bsp"
TEST = ROOT / "maps" / "campaign" / "wheat_c2_camtest.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = ROOT / "reports" / "r166_camtest_bsp.json"
LH = 12
ENT = 0


def main() -> None:
    """复制并改写 info_player_start，仅供截图。"""
    raw = BSP.read_bytes()
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    old_ent = raw[ent_off:ent_off + ent_len]
    text = old_ent.decode("utf-8", "replace")
    if '"origin" "6200.00 6200.00 551"' not in text:
        raise SystemExit("找不到原始出生点 origin")
    text = text.replace('"origin" "6200.00 6200.00 551"', '"origin" "6520 6199 539"', 1)
    text = text.replace('"angles" "0 270 0"', '"angles" "0 5 0"', 1)
    new_ent = text.encode("utf-8").rstrip(b"\x00 \r\n") + b"\n"
    if len(new_ent) % 4:
        new_ent += b"\n" * (4 - len(new_ent) % 4)
    new_off = len(raw)
    if new_off % 4:
        raw += b"\x00" * (4 - new_off % 4)
        new_off = len(raw)
    body = raw + new_ent
    header = bytearray(raw[:LH + 64 * 16])
    for i, (off, length, ver, four) in enumerate(h):
        if i == ENT:
            struct.pack_into("<iiii", header, LH + i * 16, new_off, len(new_ent), ver, four)
    final = bytes(header) + body[LH + 64 * 16:]
    TEST.write_bytes(final)
    result = {
        "test_bsp": str(TEST),
        "bytes": len(final),
        "sha256": hashlib.sha256(final).hexdigest().upper(),
        "spawn_origin": "6520 6199 539",
        "spawn_angles": "0 5 0",
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
