# -*- coding: utf-8 -*-
"""R133：把 island_c3 的 island_sand 材质名替换为同长度的 island_damp。

等长替换，只改 TEXDATA_STRING_DATA，不移动任何 lump。
"""
import hashlib
import json
import shutil
import struct
from pathlib import Path

from srctools.bsp import BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c3.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c3.bsp")
OLD_NAME = b"coord2map/island_sand\x00"
NEW_NAME = b"coord2map/island_damp\x00"
OUT = ROOT / "reports" / "r133_island_c3_wet_sand_audit.json"
LH = 12
LUMPS = 64


def sha(data: bytes):
    """计算 SHA256 并转成大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def main():
    """执行等长材质替换并写出审计。"""
    raw = BSP.read_bytes()
    assert len(raw) == 20_977_188, len(raw)
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(LUMPS)]
    idx = BSP_LUMPS.TEXDATA_STRING_DATA.value
    off, length = h[idx][0], h[idx][1]
    blob = raw[off:off + length]
    count = blob.count(OLD_NAME)
    assert count >= 1, count
    if blob.count(NEW_NAME):
        raise SystemExit("已经替换过")
    assert len(OLD_NAME) == len(NEW_NAME)
    patched = blob.replace(OLD_NAME, NEW_NAME)
    assert len(patched) == len(blob)

    final = raw[:off] + patched + raw[off + length:]
    assert len(final) == len(raw)
    BSP.write_bytes(final)
    shutil.copyfile(BSP, GAME)

    changed = []
    h2 = [struct.unpack_from("<iiii", final, LH + i * 16) for i in range(LUMPS)]
    for i in range(LUMPS):
        a, b = h[i], h2[i]
        if raw[a[0]:a[0] + a[1]] != final[b[0]:b[0] + b[1]] or a != b:
            changed.append(i)
    assert changed == [idx], changed

    audit = {
        "round": "R133",
        "map": "island_c3",
        "change": "island_sand -> island_damp (wet sand phong variant)",
        "old_size": len(raw),
        "new_size": len(final),
        "old_sha256": sha(raw),
        "new_sha256": sha(final),
        "texdata_string_data_lump": idx,
        "occurrences": count,
        "changed_lumps": changed,
        "status": "candidate",
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
