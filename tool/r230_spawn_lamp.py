# -*- coding: utf-8 -*-
"""R230：在 metro_c1 出生间已核实的天花刷体下方，补一盏现有吸顶灯模型。

位置取现有 light 实体 `-2444.37 4026.01 -604` 的正上方，灯具原点贴天花底
`z=-580`；只加 1 个 prop_static，不动 brush/NAV/PVS 结构。
"""
from __future__ import annotations

from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c1.vmf")
TARGET = "r230_metro_c1_spawn_lamp"
BLOCK = '''entity
{{
\t"id" "990179"
\t"angles" "0 0 0"
\t"classname" "prop_dynamic_override"
\t"model" "models/props_urban/ceiling_light001.mdl"
\t"origin" "-2444.37 4026.01 -580"
\t"skin" "0"
\t"targetname" "{target}"
\t"solid" "0"
\t"spawnflags" "0"
\t"rendermode" "0"
\t"rendercolor" "255 255 255"
\t"renderamt" "255"
\t"modelscale" "1.0"
\t"disableshadows" "0"
\t"fademindist" "-1"
\t"fademaxdist" "0"
\teditor
\t{{
\t\t"color" "255 255 255"
\t\t"visgroupshown" "1"
\t\t"visgroupautoshown" "1"
\t\t"logicalpos" "[0 990179]"
\t}}
}}
'''.format(target=TARGET)


def main() -> None:
    """按字节插入，保留原 CRLF 与其余内容。"""
    raw = VMF.read_bytes()
    text = raw.decode("utf-8")
    if TARGET in text:
        print("ALREADY_PRESENT")
        return
    nl = b"\r\n" if b"\r\n" in raw else b"\n"
    block = BLOCK.replace("\n", nl.decode()).encode("utf-8")
    pos = raw.rstrip().rfind(b"}")
    if pos < 0:
        raise SystemExit("NO_ROOT_CLOSE")
    new = raw[:pos] + block + nl + raw[pos:]
    if new.count(b"entity\r\n{") + new.count(b"entity\n{") != text.count("entity\n{") + text.count("entity\r\n{") + 1:
        raise SystemExit("ENTITY_COUNT_MISMATCH")
    if new.decode("utf-8").count("{") != new.decode("utf-8").count("}"):
        raise SystemExit("BRACE_MISMATCH")
    VMF.write_bytes(new)
    print(f"OK bytes {len(raw)} -> {len(new)} entities +1")


if __name__ == "__main__":
    main()
