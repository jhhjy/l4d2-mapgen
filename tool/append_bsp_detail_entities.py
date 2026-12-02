# -*- coding: utf-8 -*-
"""把旧 BSP 里 round38/39 detail 实体（prop_dynamic / prop_dynamic_override）
追加进新 BSP 的 ENTITIES lump；不重编译，不动 PVS/静态道具。

背景：这批细节当年只写进 BSP 的 ENTITIES lump，没有回写 VMF，
第40轮从 VMF 重编译后丢失。旧 BSP 的 ENTITIES 是纯文本，可直接搬运。
"""
from pathlib import Path
import struct, re, sys

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BK = WS / "maps/_all_details_round40_backup_20261125"
MAPS = sys.argv[1:] or ["skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
        "metro_c1", "metro_c2", "metro_c3",
        "island_c1", "island_c2", "island_c3", "wheat_c1"]


def blocks(text: str) -> list[str]:
    out = []
    depth = 0
    start = -1
    for i, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start >= 0:
                out.append(text[start:i + 1])
                start = -1
    return out


def detail_blocks(text: str) -> list[str]:
    picked = []
    for e in blocks(text):
        m = re.search(r'"targetname"\s+"([^"]+)"', e)
        c = re.search(r'"classname"\s+"([^"]+)"', e)
        if not m or "detail" not in m.group(1).lower():
            continue
        if c and c.group(1) == "worldspawn":
            continue
        picked.append(e)
    return picked


for name in MAPS:
    old = (BK / f"{name}.bsp").read_bytes()
    oo, ol, ov, occ = struct.unpack_from("<iiii", old, 12)
    old_ent = old[oo:oo + ol].decode("utf-8", "ignore")
    selected = detail_blocks(old_ent)

    path = WS / f"maps/campaign/{name}.bsp"
    new = path.read_bytes()
    no, nl, nv, ncc = struct.unpack_from("<iiii", new, 12)
    new_ent = new[no:no + nl].decode("utf-8", "ignore")
    have = set(re.findall(r'"targetname"\s+"([^"]+)"', new_ent))

    add = []
    for e in selected:
        m = re.search(r'"targetname"\s+"([^"]+)"', e)
        if m.group(1) in have:
            continue
        add.append(e)
        have.add(m.group(1))

    if not add:
        print(f"{name}: no missing detail entities")
        continue

    combined = new_ent.rstrip("\n") + "\n" + "\n".join(add) + "\n"
    raw = bytearray(new)
    ent_off = len(raw)
    raw.extend(combined.encode("utf-8"))
    struct.pack_into("<iiii", raw, 12, ent_off, len(combined), nv, ncc)
    path.write_bytes(raw)
    print(f"{name}: appended {len(add)} detail entities; BSP {len(new)} -> {len(raw)}")
