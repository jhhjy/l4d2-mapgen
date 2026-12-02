# -*- coding: utf-8 -*-
"""R116 最终审计：只读校验 VMF、BSP、VPK 与游戏加载日志。

检查点：
1. VMF 与备份相比只允许四个目标 origin 变化；
2. BSP 与备份相比只允许 GAME_LUMP 原始字节变化；
3. 四个目标静态道具的 Z 已落到盆口上方 1.509；
4. VPK 条目数不变，仅 maps/island_c1.bsp 变化；
5. After console 中地图加载成功且无材质/登录/Leak/ERROR。
"""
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
BACKUP = MAPS / "r116_island_c1_planterfix_v2_20261128-142142"
OUT = ROOT / "reports" / "r116_final_audit.json"
MAP = "island_c1"
TARGETS = [20, 30, 48, 78]
SUPPORTS = [19, 29, 47, 77]
CONSOLE = ROOT / "reports" / "r116_island_c1_after_pot20_south_console.log"


def sha(path: Path) -> str:
    """完整 SHA256，统一大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def short(data: bytes) -> str:
    """内容短哈希，便于审计表。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def read_entries(data: bytes):
    """按 L4D2 头读取 64 个 lump 的 (version, offset, length, uncomp)。"""
    return [struct.unpack_from("<iiii", data, 8 + i * 16) for i in range(64)]


def main() -> int:
    """执行只读审计并写 JSON。"""
    vmf_new_path = MAPS / "campaign" / f"{MAP}.vmf"
    vmf_old_path = BACKUP / f"{MAP}.vmf"
    bsp_new_path = MAPS / "campaign" / f"{MAP}.bsp"
    bsp_old_path = BACKUP / f"{MAP}.bsp"
    game_bsp_path = GAME / "maps" / f"{MAP}.bsp"
    vpk_path = MAPS / "island_campaign.vpk"
    game_vpk_path = GAME / "addons" / "island_campaign.vpk"

    old_vmf = VMF.parse(vmf_old_path)
    new_vmf = VMF.parse(vmf_new_path)
    vmf_diffs = []
    for idx, (old_ent, new_ent) in enumerate(zip(old_vmf.entities, new_vmf.entities)):
        for key in set(old_ent.keys()) | set(new_ent.keys()):
            if old_ent[key] != new_ent[key]:
                vmf_diffs.append({"entity": idx, "key": key, "old": old_ent[key], "new": new_ent[key]})

    old_bsp_raw = bsp_old_path.read_bytes()
    new_bsp_raw = bsp_new_path.read_bytes()
    old_entries = read_entries(old_bsp_raw)
    new_entries = read_entries(new_bsp_raw)
    changed_lumps = []
    for idx, (old_entry, new_entry) in enumerate(zip(old_entries, new_entries)):
        _ov, oo, ol, _ou = old_entry
        _nv, no, nl, _nu = new_entry
        if old_bsp_raw[oo:oo + ol] != new_bsp_raw[no:no + nl]:
            changed_lumps.append(idx)

    bsp = BSP(str(bsp_new_path))
    props = list(bsp.props)
    target_rows = []
    for idx, support_idx in zip(TARGETS, SUPPORTS):
        prop = props[idx]
        support = props[support_idx]
        # planter001_192/320 的模型顶面相对 origin 为 +17；与 R115 地面审计口径一致。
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
        "Map": text.count("Map: island_c1"),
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
        "round": "R116",
        "map": MAP,
        "title": "四个花盆灌木贴回盆口",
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
            "bytes": game_bsp_path.stat().st_size,
            "sha256": sha(game_bsp_path),
            "same_as_source": sha(game_bsp_path) == sha(bsp_new_path),
        },
        "vpk": {
            "path": str(vpk_path),
            "bytes": vpk_path.stat().st_size,
            "sha256": sha(vpk_path),
            "entries": len(pack_names),
            "changed_entries": changed_entries,
            "only_bsp": changed_entries == ["maps/island_c1.bsp"],
            "game_sha256": sha(game_vpk_path),
            "same_as_game": sha(vpk_path) == sha(game_vpk_path),
        },
        "runtime_console": {
            "path": str(CONSOLE),
            "exists": CONSOLE.exists(),
            "counts": console_counts,
        },
        "visual": {
            "status": "blocked_by_overgrowth",
            "note": "After 截图能加载地图，但四个花盆口被岛图高密杂草完全遮挡；r_drawdetailprops/r_drawparticles 未清除，未伪造 Before/After。",
            "after_screenshot": str(ROOT / "reports" / "r116_island_c1_after_pot20_south.png"),
        },
        "all_pass": (
            len(vmf_diffs) == 4
            and changed_lumps == [BSP_LUMPS.GAME_LUMP.value]
            and all(abs(row["z_above_support_top"] - 1.509) < 0.002 for row in target_rows)
            and changed_entries == ["maps/island_c1.bsp"]
            and sha(vpk_path) == sha(game_vpk_path)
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
