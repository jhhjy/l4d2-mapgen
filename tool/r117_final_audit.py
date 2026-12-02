# -*- coding: utf-8 -*-
"""R117 最终审计：只读校验 island_c2 的 VMF、BSP、VPK 与游戏加载日志。"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = MAPS / "r117_island_c2_planterfix_20261128-143326"
OUT = ROOT / "reports" / "r117_final_audit.json"
MAP = "island_c2"
TARGETS = [22, 32, 52, 58, 77]
SUPPORTS = [21, 31, 51, 57, 76]
CONSOLE = ROOT / "reports" / "r117_island_c2_after_pot32_console.log"


def sha(path: Path) -> str:
    """完整 SHA256，统一大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def short(data: bytes) -> str:
    """内容短哈希。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def entries(data: bytes):
    """读取 64 个 lump 头。"""
    return [struct.unpack_from("<iiii", data, 8 + i * 16) for i in range(64)]


def main() -> int:
    """执行只读审计并写 JSON。"""
    vmf_new_path = MAPS / "campaign" / f"{MAP}.vmf"
    vmf_old_path = BACKUP / f"{MAP}.vmf"
    bsp_new_path = MAPS / "campaign" / f"{MAP}.bsp"
    bsp_old_path = BACKUP / f"{MAP}.bsp"
    game_bsp = GAME / "maps" / f"{MAP}.bsp"
    vpk_path = MAPS / "island_campaign.vpk"
    game_vpk = GAME / "addons" / "island_campaign.vpk"

    old_vmf = VMF.parse(vmf_old_path)
    new_vmf = VMF.parse(vmf_new_path)
    vmf_diffs = []
    for idx, (a, b) in enumerate(zip(old_vmf.entities, new_vmf.entities)):
        for key in set(a.keys()) | set(b.keys()):
            if a[key] != b[key]:
                vmf_diffs.append({"entity": idx, "key": key, "old": a[key], "new": b[key]})

    old_raw = bsp_old_path.read_bytes()
    new_raw = bsp_new_path.read_bytes()
    old_entries = entries(old_raw)
    new_entries = entries(new_raw)
    changed_lumps = []
    for idx, (old_entry, new_entry) in enumerate(zip(old_entries, new_entries)):
        _ov, oo, ol, _ou = old_entry
        _nv, no, nl, _nu = new_entry
        if old_raw[oo:oo + ol] != new_raw[no:no + nl]:
            changed_lumps.append(idx)

    bsp = BSP(str(bsp_new_path))
    props = list(bsp.props)
    target_rows = []
    for idx, support_idx in zip(TARGETS, SUPPORTS):
        prop = props[idx]
        support = props[support_idx]
        support_top = round(support.origin.z + 17.0, 3)
        target_rows.append({
            "index": idx,
            "model": str(prop.model),
            "origin": [round(prop.origin.x, 3), round(prop.origin.y, 3), round(prop.origin.z, 3)],
            "support_index": support_idx,
            "support_model": str(support.model),
            "support_origin": [round(support.origin.x, 3), round(support.origin.y, 3), round(support.origin.z, 3)],
            "support_top": support_top,
            "z_above_support_top": round(prop.origin.z - support_top, 3),
        })

    pack = VPK(vpk_path)
    pack_names = sorted(pack.filenames())
    old_pack = VPK(BACKUP / "island_campaign.vpk")
    old_names = sorted(old_pack.filenames())
    changed_entries = [name for name in old_names if short(pack[name].read()) != short(old_pack[name].read())]

    text = CONSOLE.read_text(encoding="utf-8", errors="replace") if CONSOLE.exists() else ""
    console_counts = {
        "Map": text.count("Map: island_c2"),
        "R116_CAM": text.count("R116_CAM"),
        "R116_PREP": text.count("R116_PREP"),
        "R116_CFG_LOADED": text.count("R116_CFG_LOADED"),
        "not_final": text.count("This map is not final"),
        "missing_stringtable": text.count("missing stringtable dictionary"),
        "material_error": text.count("Error reading material") + text.count("Material not found"),
        "no_steam_logon": text.count("No Steam logon"),
        "leak": text.count("Leak"),
        "error": text.count("ERROR"),
    }

    result = {
        "round": "R117",
        "map": MAP,
        "title": "五个花盆灌木贴回盆口",
        "backup": str(BACKUP),
        "vmf": {
            "bytes": vmf_new_path.stat().st_size,
            "sha256": sha(vmf_new_path),
            "entities": len(new_vmf.entities),
            "field_diffs": len(vmf_diffs),
            "diffs": vmf_diffs,
        },
        "bsp": {
            "bytes": bsp_new_path.stat().st_size,
            "sha256": sha(bsp_new_path),
            "props": len(props),
            "changed_lumps": [BSP_LUMPS(i).name for i in changed_lumps],
            "only_game_lump": changed_lumps == [BSP_LUMPS.GAME_LUMP.value],
            "targets": target_rows,
        },
        "game_loose_bsp": {
            "bytes": game_bsp.stat().st_size,
            "sha256": sha(game_bsp),
            "same_as_source": sha(game_bsp) == sha(bsp_new_path),
        },
        "vpk": {
            "path": str(vpk_path),
            "bytes": vpk_path.stat().st_size,
            "sha256": sha(vpk_path),
            "entries": len(pack_names),
            "changed_entries": changed_entries,
            "only_bsp": changed_entries == ["maps/island_c2.bsp"],
            "game_sha256": sha(game_vpk),
            "same_as_game": sha(vpk_path) == sha(game_vpk),
        },
        "runtime_console": {"path": str(CONSOLE), "exists": CONSOLE.exists(), "counts": console_counts},
        "visual": {
            "status": "blocked_by_overgrowth",
            "note": "After 能加载新 BSP，但花盆口被 island 高密杂草完全遮挡；不伪造 Before/After。",
            "after_screenshot": str(ROOT / "reports" / "r117_island_c2_after_pot32.png"),
        },
        "all_pass": (
            len(vmf_diffs) == 5
            and changed_lumps == [BSP_LUMPS.GAME_LUMP.value]
            and all(abs(row["z_above_support_top"] - 1.509) < 0.002 for row in target_rows)
            and changed_entries == ["maps/island_c2.bsp"]
            and sha(vpk_path) == sha(game_vpk)
            and console_counts["Map"] >= 1
            and console_counts["material_error"] == 0
            and console_counts["no_steam_logon"] == 0
            and console_counts["leak"] == 0
            and console_counts["error"] == 0
        ),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
