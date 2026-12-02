# -*- coding: utf-8 -*-
"""R190：在 metro_c3 开阔地面裸测 bench_indoor001a 是否能渲染。

选点 (-850,-2045,-767)：位于出生点西侧、默认镜头前方；
避开 survivor_start_1(-884,-2079)、weapon_smg_spawn(-874,-2019)、
luggage(-860,-1998) 与 trashcan(-860,-1959)。只替换 R185 长椅 target。
"""
from __future__ import annotations

import hashlib
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "metro_c3.bsp"
VMF = ROOT / "maps" / "campaign" / "metro_c3.vmf"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\metro_c3.bsp")
TARGET = "r190_metro_c3_open_bench"

NEW = '''{
"classname" "prop_dynamic_override"
"targetname" "r190_metro_c3_open_bench"
"model" "models/props_urban/bench001.mdl"
"origin" "-850.00 -2045.00 -767.00"
"angles" "0 -135 0"
"solid" "6"
"modelscale" "0.6"
"spawnflags" "0"
"rendermode" "0"
}'''


def sha(p: Path) -> str:
    """返回 SHA256，用于记录源/游戏副本一致。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def main() -> int:
    """同一 target 原地替换；先清旧尾部 NUL，避免双终止。"""
    raw = bytearray(BSP.read_bytes())
    off, ln, ver, four = struct.unpack_from("<iiii", raw, 12)
    text = bytes(raw[off:off + ln]).decode("utf8", "ignore").replace("\x00", "")
    i = text.find(f'"targetname" "{TARGET}"')
    if i < 0:
        raise SystemExit("BSP_TARGET_MISSING")
    s, e = text.rfind("{", 0, i), text.find("}", i)
    text = text[:s] + NEW + text[e + 1:]
    data = (text.strip() + "\n\x00").encode("utf8")
    raw = bytearray(raw[:off] + data)
    struct.pack_into("<iiii", raw, 12, len(raw) - len(data), len(data), ver, four)
    BSP.write_bytes(raw)

    vt = VMF.read_text(encoding="utf8")
    i = vt.find(f'"targetname" "{TARGET}"')
    if i < 0:
        raise SystemExit("VMF_TARGET_MISSING")
    s, e = vt.rfind("{", 0, i), vt.find("}", i)
    vt = vt[:s] + NEW + vt[e + 1:]
    VMF.write_text(vt, encoding="utf8")

    shutil.copy2(BSP, GAME)
    print(f"BSP_BYTES={BSP.stat().st_size} VMF_BYTES={VMF.stat().st_size} GAME_BYTES={GAME.stat().st_size}")
    print(f"BSP_SHA={sha(BSP)} VMF_SHA={sha(VMF)} GAME_SAME={sha(GAME)==sha(BSP)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
