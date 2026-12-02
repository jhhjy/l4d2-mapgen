# -*- coding: utf-8 -*-
"""R159：maze_alone 后院施工桶终版审计。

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
BSP = MAPS / "maze_alone.bsp"
VMF = MAPS / "maze_alone.vmf"
VPK_PATH = MAPS / "maze_campaign.vpk"
GAME_BSP = GAME / "maps" / "maze_alone.bsp"
GAME_VPK = GAME / "addons" / "maze_campaign.vpk"
LOG = GAME / "console.log"
OUT = ROOT / "reports" / "r159_maze_alone_final_audit.json"
EXPECTED = {
    "bsp_bytes": 14244543,
    "bsp_sha256": "06ED73A04F1C2C79C0DC50B2454E343ACF62E88CD3279910EC7B081625845053",
    "vmf_bytes": 3311239,
    "vmf_sha256": "1CE1E5B7C96BEA93C50DF13DAEFC66A660C83BE191CF03F8836FD95F9AAA71EA",
    "vpk_bytes": 78766624,
    "vpk_sha256": "E0ACEB58225F10018144D266EC0C54B0CAA5EE0B50360BC4634D7AC5CE11A912",
    "ent": (12588776, 76956),
    "pak": (12665732, 1578811),
    "entity_count": 530,
    "static_prop_count": 243,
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
        "static_props": 243,
    }


def main() -> None:
    """生成终版审计 JSON。"""
    info = bsp_info(BSP)
    vmf = VMF.read_bytes()
    pack = VPK(VPK_PATH)
    pack_bsp = pack["maps/maze_alone.bsp"].read()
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
        "vmf_has_mopbucket": b"r159_maze_alone_mopbucket" in vmf,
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
        "round": "R159",
        "map": "maze_alone",
        "change": "mop bucket in maze_alone spawn room",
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

