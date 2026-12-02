# -*- coding: utf-8 -*-
"""R111：只读审计哪些 VPK 含有 wheat_stubble 材质副本。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME_ADDONS = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons")
OUT = ROOT / "reports" / "r111_wheat_pack_audit.json"
TARGET_NAMES = {
    "materials/coord2map/wheat_stubble.vtf",
    "materials/coord2map/wheat_stubble_n.vtf",
    "materials/coord2map/wheat_stubble.vmt",
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def audit_pack(path: Path):
    """读取包内目标条目；不写包。"""
    if not path.exists() or path.stat().st_size < 100:
        return None
    try:
        pack = VPK(path)
        names = sorted(pack.filenames())
        found = {}
        for n in sorted(TARGET_NAMES & set(names)):
            data = pack[n].read()
            found[n] = {"bytes": len(data), "sha256": sha(data)}
        return {"path": str(path), "bytes": path.stat().st_size, "entries": len(names),
                "target_entries": found}
    except Exception as exc:
        return {"path": str(path), "error": repr(exc)}


def main() -> None:
    packs = []
    for p in sorted(MAPS.glob("*.vpk")):
        if p.stat().st_size > 100:
            packs.append(p)
    for p in sorted(GAME_ADDONS.glob("*.vpk")):
        packs.append(p)
    result = [x for x in (audit_pack(p) for p in packs) if x]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"target": sorted(TARGET_NAMES), "packs": result},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    for x in result:
        if x.get("target_entries"):
            print(f"PACK={x['path']} entries={x['entries']} targets={json.dumps(x['target_entries'], ensure_ascii=False)}")
    print(f"OUT={OUT}")


if __name__ == "__main__":
    main()
