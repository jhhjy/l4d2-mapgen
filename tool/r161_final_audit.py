# -*- coding: utf-8 -*-
"""R161：wheat_c3 后院施工桶终版审计。

核对源 BSP/VMF/VPK、游戏 loose/addons、包内 BSP 哈希、实体/静态道具数量和 console 错误。
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

from srctools.bsp import BSP as BSPFile
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP = MAPS / "campaign" / "wheat_c3.bsp"
VMF = MAPS / "campaign" / "wheat_c3.vmf"
VPK_PATH = MAPS / "wheat_campaign.vpk"
GAME_BSP = GAME / "maps" / "wheat_c3.bsp"
GAME_VPK = GAME / "addons" / "wheat_campaign.vpk"
LOG = GAME / "console.log"
OUT = ROOT / "reports" / "r161_wheat_c3_final_audit.json"
EXPECTED = {
    "bsp_bytes": 15247000,
    "bsp_sha256": "0775EAA510FD3ED4F72A50C6E28084A41C61FD67768829DE6951739B83D3E6E7",
    "vmf_bytes": 2653463,
    "vmf_sha256": "8EAC8BBED95CDC7263063501369EA288A52DC45AD249A7CF9131324C4B38C58D",
    "vpk_bytes": 111627024,
    "vpk_sha256": "CB9230EC14855D53433B19EC8A1A55747AD13D11521349BCA5506619AC168D41",
    "ent": (7814348, 232352),
    "pak": (8046700, 1578530),
    "entity_count": 1006,
    "static_prop_count": 1658,
}

def sha(path: Path) -> str:
    """文件 SHA256，统一大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def bsp_info(path: Path) -> dict:
    """读取 BSP 头、实体数、静态道具数。"""
    raw = path.read_bytes()
    h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
    ent = raw[h[0][0]:h[0][0] + h[0][1]].decode("utf-8", errors="ignore")
    props = raw[h[26][0]:h[26][0] + h[26][1]] if h[26][1] else b""
    return {
        "bytes": len(raw),
        "sha256": sha(path),
        "ent": [h[0][0], h[0][1]],
        "pak": [h[40][0], h[40][1]],
        "entities": len(list(BSPFile(path).ents.entities)),
        "static_props": len(list(BSPFile(path).static_props())),
    }


def main() -> None:
    """生成终版审计 JSON。"""
    info = bsp_info(BSP)
    vmf = VMF.read_bytes()
    pack = VPK(VPK_PATH)
    pack_bsp = pack["maps/wheat_c3.bsp"].read()
    pack_sha = hashlib.sha256(pack_bsp).hexdigest().upper()
    game_sha = sha(GAME_BSP)
    addon_sha = sha(GAME_VPK)
    log = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad_patterns = re.findall(
        r"This map is not final|missing stringtable dictionary|Error reading material|"
        r"Material not found|not precached|CModelLoader|MapEntity|Engine Error|Leak|"
        r"classname missing", log, re.I
    )
    checks = {
        "bsp_bytes": info["bytes"] == EXPECTED["bsp_bytes"],
        "bsp_sha256": info["sha256"] == EXPECTED["bsp_sha256"],
        "vmf_bytes": len(vmf) == EXPECTED["vmf_bytes"],
        "vmf_sha256": hashlib.sha256(vmf).hexdigest().upper() == EXPECTED["vmf_sha256"],
        "vmf_has_haybale": b"r161_wheat_c3_haybale" in vmf,
        "ent_layout": tuple(info["ent"]) == EXPECTED["ent"],
        "pak_layout": tuple(info["pak"]) == EXPECTED["pak"],
        "pack_bsp_matches": pack_sha == EXPECTED["bsp_sha256"],
        "game_loose_matches": game_sha == EXPECTED["bsp_sha256"],
        "game_addon_matches": addon_sha == EXPECTED["vpk_sha256"],
        "console_nonempty": len(log.encode("utf-8")) > 0,
        "host_changelevel_zero": "Host_Changelevel" not in log,
        "no_bad_lines": not bad_patterns,
    }
    audit = {
        "round": "R161",
        "map": "wheat_c3",
        "change": "single wrapped hay bale in wheat_c3 farmyard between truck and tractor",
        "source": info,
        "vmf": {"bytes": len(vmf), "sha256": hashlib.sha256(vmf).hexdigest().upper()},
        "vpk": {
            "bytes": VPK_PATH.stat().st_size,
            "sha256": sha(VPK_PATH),
            "entries": len(pack),
            "pack_bsp_sha256": pack_sha,
        },
        "game": {"loose_sha256": game_sha, "addon_sha256": addon_sha},
        "console": {"bytes": len(log.encode("utf-8")), "bad_lines": bad_patterns},
        "checks": checks,
        "all_pass": all(checks.values()),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

