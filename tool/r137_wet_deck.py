# -*- coding: utf-8 -*-
"""R137：island_c1 木甲板换成湿甲板材质。

只做等长 stringtable 替换：coord2map/island_wood -> coord2map/island_deck。
不移动任何 lump、不改几何/实体/光照；新 VMT 复用原木纹与法线，仅增加湿面 phong。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from srctools.bsp import BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c1.bsp"
VMT_DIR = ROOT / "maps" / "r137_vmt"
VMT = VMT_DIR / "island_deck.vmt"
OUT = ROOT / "reports" / "r137_island_c1_wet_deck_audit.json"
OLD = b"coord2map/island_wood\x00"
NEW = b"coord2map/island_deck\x00"
LUMPS = 64
HEADER = 12


def sha(data: bytes) -> str:
    """计算 SHA256 大写十六进制。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> None:
    """生成湿甲板 VMT，并替换 island_c1 的唯一木甲板材质字符串。"""
    raw = BSP.read_bytes()
    assert len(raw) == 11_464_524, len(raw)
    headers = [struct.unpack_from("<iiii", raw, HEADER + i * 16) for i in range(LUMPS)]
    str_idx = BSP_LUMPS.TEXDATA_STRING_DATA.value
    str_off, str_len = headers[str_idx][0], headers[str_idx][1]
    blob = raw[str_off:str_off + str_len]
    count = blob.count(OLD)
    assert count == 1, count

    # 等长替换，保证 stringtable 总长度不变；只改这一个 lump。
    assert len(OLD) == len(NEW), (len(OLD), len(NEW))
    patched = blob.replace(OLD, NEW)
    final = raw[:str_off] + patched + raw[str_off + str_len:]
    assert len(final) == len(raw)

    # 新材质：保留原木纹与法线，只增加潮湿高光；不压得太黑，避免船舱更暗。
    VMT_DIR.mkdir(parents=True, exist_ok=True)
    VMT.write_text(
        '"LightmappedGeneric"\n'
        '{\n'
        '\t"$basetexture" "coord2map/island_wood"\n'
        '\t"$bumpmap" "coord2map/island_wood_n"\n'
        '\t"$surfaceprop" "wood"\n'
        '\t"$phong" "1"\n'
        '\t"$phongexponent" "10"\n'
        '\t"$phongboost" "2.2"\n'
        '\t"$phongfresnelranges" "[0.18 0.55 1.0]"\n'
        '\t"$phongtint" "[0.92 0.96 1.0]"\n'
        '\t"$color2" "[0.72 0.74 0.76]"\n'
        '\t"%keywords" "l4d2"\n'
        '}\n',
        encoding="utf-8",
    )

    BSP.write_bytes(final)

    # 审计：只允许 TEXDATA_STRING_DATA 变化，其它 63 个 lump 的 offset/length/字节不变。
    headers2 = [struct.unpack_from("<iiii", final, HEADER + i * 16) for i in range(LUMPS)]
    changed = []
    for i in range(LUMPS):
        a, b = headers[i], headers2[i]
        if a != b or raw[a[0]:a[0] + a[1]] != final[b[0]:b[0] + b[1]]:
            changed.append(i)
    assert changed == [str_idx], changed

    audit = {
        "round": "R137",
        "map": "island_c1",
        "change": "coord2map/island_wood -> coord2map/island_deck (wet deck phong)",
        "old_size": len(raw),
        "new_size": len(final),
        "old_sha256": sha(raw),
        "new_sha256": sha(final),
        "texdata_string_data_lump": str_idx,
        "occurrences": count,
        "changed_lumps": changed,
        "vmt": str(VMT),
        "vmt_sha256": sha(VMT.read_bytes()),
        "status": "candidate",
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
