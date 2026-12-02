# -*- coding: utf-8 -*-
"""R244：只读比较 metro_c2 新旧 BSP 的实体、PAK、DCT。

不写任何文件；先确认重编译没有丢实体/丢 DCT，再决定合并安装。
"""
from __future__ import annotations

import hashlib
import io
import json
import zipfile
from collections import Counter
from pathlib import Path

from srctools.bsp import BSP as BSPFile, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BACKUP = Path(r"D:\L4D2_Work\r244_metro_c2_tactile_20261201-075521")
BSP = ROOT / "maps" / "campaign" / "metro_c2.bsp"
OLD_BSP = BACKUP / "metro_c2_pre.bsp"
OUT = ROOT / "reports" / "r244_metro_c2_bsp_audit.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def pak_entries(path: Path) -> tuple[dict[str, bytes], dict[str, int]]:
    """返回 PAK 条目字节和每条压缩方法编号。"""
    b = BSPFile(path)
    raw = b.get_lump(BSP_LUMPS.PAKFILE)
    if not raw:
        return {}, {}
    data: dict[str, bytes] = {}
    methods: dict[str, int] = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for info in z.infolist():
            data[info.filename] = z.read(info.filename)
            methods[info.filename] = info.compress_type
    return data, methods


def ent_ids(path: Path) -> list[str]:
    """按 classname/targetname/model 组成可比对的身份串。"""
    b = BSPFile(path)
    out = []
    for e in b.ents.entities:
        out.append(
            "|".join(
                [
                    e["classname"],
                    e.get("targetname", ""),
                    e.get("model", ""),
                ]
            )
        )
    return out


def main() -> int:
    old_pak, old_methods = pak_entries(OLD_BSP)
    new_pak, new_methods = pak_entries(BSP)
    old_ents = ent_ids(OLD_BSP)
    new_ents = ent_ids(BSP)

    old_classes = Counter(x.split("|", 1)[0] for x in old_ents)
    new_classes = Counter(x.split("|", 1)[0] for x in new_ents)
    old_set = Counter(old_ents)
    new_set = Counter(new_ents)
    old_only = sorted((old_set - new_set).elements())
    new_only = sorted((new_set - old_set).elements())

    old_static = len(list(BSPFile(OLD_BSP).props))
    new_static = len(list(BSPFile(BSP).props))

    audit = {
        "round": "R244",
        "map": "metro_c2",
        "old_bsp": {"bytes": OLD_BSP.stat().st_size, "sha256": sha(OLD_BSP)},
        "new_bsp": {"bytes": BSP.stat().st_size, "sha256": sha(BSP)},
        "entities": {
            "old": len(old_ents),
            "new": len(new_ents),
            "old_static_props": old_static,
            "new_static_props": new_static,
            "old_only": old_only,
            "new_only": new_only,
            "selected_counts_old": {k: old_classes.get(k, 0) for k in ("func_brush", "func_detail", "prop_static", "prop_dynamic", "prop_dynamic_override")},
            "selected_counts_new": {k: new_classes.get(k, 0) for k in ("func_brush", "func_detail", "prop_static", "prop_dynamic", "prop_dynamic_override")},
        },
        "pak": {
            "old_entries": len(old_pak),
            "new_entries": len(new_pak),
            "old_names": sorted(old_pak),
            "new_names": sorted(new_pak),
            "old_only": sorted(set(old_pak) - set(new_pak)),
            "new_only": sorted(set(new_pak) - set(old_pak)),
            "old_methods": old_methods,
            "new_methods": new_methods,
            "old_dct": [x for x in old_pak if x.endswith(".dct")],
            "new_dct": [x for x in new_pak if x.endswith(".dct")],
        },
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
