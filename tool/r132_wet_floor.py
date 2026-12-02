# -*- coding: utf-8 -*-
"""R132：把 island_c2 的 island_wood 材质名替换为同长度的 island_w00d。

invariant：材质名等长，不改变 TEXDATA_STRING_DATA 长度，因此不移动任何 lump。
"""
import hashlib
import json
import shutil
import struct
from pathlib import Path

from srctools.bsp import BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c2.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c2.bsp")
OLD_NAME = b"coord2map/island_wood\x00"
NEW_NAME = b"coord2map/island_w00d\x00"
OUT = ROOT / "reports" / "r132_island_c2_wet_floor_audit.json"
LH = 12
LUMPS = 64


def sha(data: bytes):
    return hashlib.sha256(data).hexdigest().upper()


def main():
    raw = BSP.read_bytes()
    assert len(raw) == 11_737_136, len(raw)
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(LUMPS)]
    idx = BSP_LUMPS.TEXDATA_STRING_DATA.value
    off, length = h[idx][0], h[idx][1]
    blob = raw[off:off + length]
    count = blob.count(OLD_NAME)
    assert count == 1, count
    if blob.count(NEW_NAME):
        raise SystemExit("已经替换过")
    assert len(OLD_NAME) == len(NEW_NAME)
    patched = blob.replace(OLD_NAME, NEW_NAME)
    assert len(patched) == len(blob)

    final = raw[:off] + patched + raw[off + length:]
    assert len(final) == len(raw)
    BSP.write_bytes(final)
    shutil.copyfile(BSP, GAME)

    # 只应改变 TEXDATA_STRING_DATA，其它 63 lump 的原始数据一致。
    changed = []
    h2 = [struct.unpack_from("<iiii", final, LH + i * 16) for i in range(LUMPS)]
    for i in range(LUMPS):
        a, b = h[i], h2[i]
        if raw[a[0]:a[0] + a[1]] != final[b[0]:b[0] + b[1]] or a != b:
            changed.append(i)
    assert changed == [idx], changed

    audit = {
        "round": "R132",
        "map": "island_c2",
        "change": "island_wood -> island_w00d (wet phong variant)",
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
