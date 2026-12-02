# -*- coding: utf-8 -*-
"""从指定旧 BSP 追加 detail 实体到新 BSP。
用法：python append_details_from.py 旧.bsp 新.bsp
只追加 targetname 含 detail 的实体，按目标名去重，并清理 ENT 中间 NUL。
"""
import re
import struct
import sys
from pathlib import Path


def blocks(text: str) -> list[str]:
    """按大括号配对切顶层实体。"""
    out, depth, start = [], 0, -1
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
    """筛出带 detail targetname 的实体块。"""
    picked = []
    for e in blocks(text):
        tn = re.search(r'"targetname"\s+"([^"]+)"', e)
        cn = re.search(r'"classname"\s+"([^"]+)"', e)
        if not tn or "detail" not in tn.group(1).lower():
            continue
        if cn and cn.group(1) == "worldspawn":
            continue
        picked.append(e)
    return picked


old_path, new_path = map(Path, sys.argv[1:3])
old = old_path.read_bytes()
oo, ol, ov, oc = struct.unpack_from("<iiii", old, 12)
selected = detail_blocks(old[oo:oo + ol].decode("utf-8", "ignore"))

new = new_path.read_bytes()
no, nl, nv, nc = struct.unpack_from("<iiii", new, 12)
new_ent = new[no:no + nl].decode("utf-8", "ignore").replace("\x00", "")
have = set(re.findall(r'"targetname"\s+"([^"]+)"', new_ent))
add = []
for e in selected:
    tn = re.search(r'"targetname"\s+"([^"]+)"', e).group(1)
    if tn not in have:
        add.append(e)
        have.add(tn)

clean = new_ent.rstrip("\n") + "\n"
if add:
    clean += "\n".join(add) + "\n"
clean += "\x00"
raw = bytearray(new)
ent_off = len(raw)
raw.extend(clean.encode("utf-8"))
struct.pack_into("<iiii", raw, 12, ent_off, len(clean), nv, nc)
new_path.write_bytes(raw)
print(f"{new_path.name}: appended {len(add)} detail entities, ENT {nl} -> {len(clean)} bytes, BSP {len(new)} -> {len(raw)}")
