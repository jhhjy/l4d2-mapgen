# -*- coding: utf-8 -*-
"""R249：审计重打后的 maze_campaign.vpk 是否只更新 c2 BSP。"""
from __future__ import annotations

import hashlib
import io
import json
import struct
import zipfile
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BACKUP = Path(r"D:\L4D2_Work\r249_maze_c2_uturn_20261201-113157")
NEW_VPK = ROOT / "maps" / "maze_campaign.vpk"
OLD_VPK = BACKUP / "maze_campaign_pre.vpk"
FINAL_BSP = ROOT / "maps" / "campaign" / "maze_c2.bsp"
OUT = ROOT / "reports" / "r249_maze_c2_vpk_audit.json"


def sha(data: bytes) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """逐项对比新旧包内关键条目。"""
    new = VPK(str(NEW_VPK))
    old = VPK(str(OLD_VPK))
    c2 = new["maps", "maze_c2.bsp"]
    c2_data = c2.read()
    pak_off, pak_len, _, _ = struct.unpack_from("<iiii", c2_data, 12 + 40 * 16)
    pak_zip = zipfile.ZipFile(io.BytesIO(c2_data[pak_off:pak_off + pak_len]))
    pak_names = pak_zip.namelist()
    audit = {
        "round": "R249",
        "map": "maze_c2",
        "old_vpk_bytes": OLD_VPK.stat().st_size,
        "old_vpk_sha256": sha(OLD_VPK.read_bytes()),
        "new_vpk_bytes": NEW_VPK.stat().st_size,
        "new_vpk_sha256": sha(NEW_VPK.read_bytes()),
        "old_entries": len(old),
        "new_entries": len(new),
        "c2_bsp": {
            "old_pack_bytes": old["maps", "maze_c2.bsp"].size,
            "new_pack_bytes": c2.size,
            "new_pack_sha256": sha(c2_data),
            "final_file_bytes": FINAL_BSP.stat().st_size,
            "final_file_sha256": sha(FINAL_BSP.read_bytes()),
            "matches_final": c2_data == FINAL_BSP.read_bytes(),
        },
        "c2_nav": {
            "pack_bytes": new["maps", "maze_c2.nav"].size,
            "sha256": sha(new["maps", "maze_c2.nav"].read()),
        },
        "c3_bsp_unchanged": {
            "old_bytes": old["maps", "maze_c3.bsp"].size,
            "new_bytes": new["maps", "maze_c3.bsp"].size,
            "old_sha256": sha(old["maps", "maze_c3.bsp"].read()),
            "new_sha256": sha(new["maps", "maze_c3.bsp"].read()),
        },
        "maze_alone_bsp_unchanged": {
            "old_bytes": old["maps", "maze_alone.bsp"].size,
            "new_bytes": new["maps", "maze_alone.bsp"].size,
            "old_sha256": sha(old["maps", "maze_alone.bsp"].read()),
            "new_sha256": sha(new["maps", "maze_alone.bsp"].read()),
        },
        "c2_bsp_has_dct": "stringtable_dictionary.dct" in pak_names,
        "c2_pak_entries": pak_names,
    }
    audit["pass"] = (
        audit["new_entries"] == audit["old_entries"]
        and audit["c2_bsp"]["matches_final"]
        and audit["c2_bsp_has_dct"]
        and audit["c3_bsp_unchanged"]["old_sha256"] == audit["c3_bsp_unchanged"]["new_sha256"]
        and audit["maze_alone_bsp_unchanged"]["old_sha256"] == audit["maze_alone_bsp_unchanged"]["new_sha256"]
    )
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if audit["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
