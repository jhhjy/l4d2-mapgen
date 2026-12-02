# -*- coding: utf-8 -*-
"""R230：不重编译，把出生间吸顶灯实体追加到旧 BSP 的 ENTITIES lump。

旧 BSP 自带 dictionary.txt，能避开重编译后 `missing stringtable dictionary`
警告；灯具使用本图已 precache 的 ceiling_light001 模型。
"""
from __future__ import annotations

import struct
from pathlib import Path

BSP = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c1.bsp")
TARGET = "r230_metro_c1_spawn_lamp"
BLOCK = '''{
\t"id" "990179"
\t"angles" "0 0 0"
\t"classname" "prop_dynamic_override"
\t"model" "models/props_urban/ceiling_light001.mdl"
\t"origin" "-2444.37 4026.01 -582"
\t"skin" "0"
\t"targetname" "r230_metro_c1_spawn_lamp"
\t"solid" "0"
\t"spawnflags" "0"
\t"rendermode" "0"
\t"rendercolor" "255 255 255"
\t"renderamt" "255"
\t"modelscale" "0.75"
\t"disableshadows" "0"
\t"fademindist" "-1"
\t"fademaxdist" "0"
}
'''


def main() -> None:
    """追加实体块，并把 ENTITIES lump 指向文件尾部的新文本。"""
    raw = bytearray(BSP.read_bytes())
    ent_off, ent_len, version, checksum = struct.unpack_from("<iiii", raw, 12)
    old = raw[ent_off:ent_off + ent_len].decode("utf-8", "ignore")
    if TARGET in old:
        print("ALREADY_PRESENT")
        return
    combined = old.rstrip("\r\n") + "\n" + BLOCK
    new_off = len(raw)
    raw.extend(combined.encode("utf-8"))
    struct.pack_into("<iiii", raw, 12, new_off, len(combined.encode("utf-8")), version, checksum)
    BSP.write_bytes(raw)
    print(f"OK BSP {len(raw)} ENT {ent_len} -> {len(combined.encode('utf-8'))} at {new_off}")


if __name__ == "__main__":
    main()



