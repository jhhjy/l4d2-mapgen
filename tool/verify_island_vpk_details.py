# -*- coding: utf-8 -*-
"""生成海岛 VPK 打包校验 JSON。"""
import hashlib
import json
from pathlib import Path
from srctools.filesys import get_filesystem

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VPK = ROOT / "maps" / "island_campaign.vpk"
ADDON = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons\island_campaign.vpk")


def sha1(b: bytes) -> str:
    return hashlib.sha1(b).hexdigest().upper()


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()

fs = get_filesystem(str(VPK))
inner = {}
for name in ("maps/island_c1.bsp", "maps/island_c2.bsp", "maps/island_c3.bsp"):
    with fs[name].open_bin() as f:
        data = f.read()
    inner[name] = {"size": len(data), "sha1": sha1(data)}

out = {
    "generated_at": "2026-11-22",
    "vpk": str(VPK),
    "vpk_size": VPK.stat().st_size,
    "vpk_sha256": sha256(VPK),
    "addon": str(ADDON),
    "addon_size": ADDON.stat().st_size,
    "addon_sha256": sha256(ADDON),
    "same": VPK.stat().st_size == ADDON.stat().st_size and sha256(VPK) == sha256(ADDON),
    "inner": inner,
}
p = ROOT / "reports" / "island_vpk_details_20261122.json"
p.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=2))
print(f"[WRITE] {p}")
