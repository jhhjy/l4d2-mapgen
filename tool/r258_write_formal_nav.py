# -*- coding: utf-8 -*-
"""R258：把 4 面手工 NAV 写回正式 skyscraper_c2，头 offset 改为正式 BSP 长度。"""
import hashlib, json, struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAND = ROOT / "reports" / "r258_manual_nav_backup_20261201-193209" / "after_merge.nav"
FORMAL_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\skyscraper_c2.bsp")
GAME_NAV = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\skyscraper_c2.nav")
OUT = ROOT / "reports" / "r258_formal_nav_write.json"

data = bytearray(CAND.read_bytes())
struct.pack_into("<I", data, 12, FORMAL_BSP.stat().st_size)
GAME_NAV.write_bytes(data)
# 同步一份到工程 campaign 目录，便于后续仓库/打包引用。
proj_nav = ROOT / "maps" / "campaign" / "skyscraper_c2.nav"
proj_nav.write_bytes(data)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()

res = {
    "candidate_bytes": CAND.stat().st_size,
    "formal_bsp_bytes": FORMAL_BSP.stat().st_size,
    "formal_bsp_sha256": sha(FORMAL_BSP),
    "formal_nav_bytes": GAME_NAV.stat().st_size,
    "formal_nav_sha256": sha(GAME_NAV),
    "proj_nav_bytes": proj_nav.stat().st_size,
    "proj_nav_sha256": sha(proj_nav),
    "header_bsp_size": struct.unpack_from("<I", data, 12)[0],
}
OUT.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=2))
print("BACKUP", r"D:\L4D2_Work\r258_skyscraper_c2_nav_20261201-193650")
