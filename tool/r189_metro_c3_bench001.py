# -*- coding: utf-8 -*-
"""R189：把 metro_c3 的 R185 长椅实体换成 bench001，贴西墙落到地面。

R185 的 bench_indoor001a 在默认和抬视角下都不渲染；R186 已证明
models/props_urban/bench001.mdl 在游戏里可见。本脚本只替换同一 target，
不改其他实体，失败可回滚 R188 的 AC973B 版本。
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
TARGET = "r185_metro_c3_wall_bench"

# bench001 原始 hull 约 78×33.67×48.43；0.6 倍后深约 20.2，背板贴到西墙 x=-978.2
NEW = '''{
"classname" "prop_dynamic"
"targetname" "r189_metro_c3_wall_bench"
"model" "models/props_urban/bench001.mdl"
"origin" "-968.10 -2020.00 -766.50"
"angles" "0 90 0"
"solid" "0"
"modelscale" "0.6"
"fadedist" "2000"
"spawnflags" "0"
"rendermode" "0"
}'''


def sha(p: Path) -> str:
    """返回 SHA256，用于记录源/游戏副本一致。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def main() -> int:
    """同一 target 原地替换，不重复追加实体块。"""
    raw = bytearray(BSP.read_bytes())
    off, ln, ver, four = struct.unpack_from("<iiii", raw, 12)
    text = bytes(raw[off:off + ln]).decode("utf8", "ignore")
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
