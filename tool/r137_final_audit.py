# -*- coding: utf-8 -*-
"""R137：island_c1 撤离油灯的最终审计。

只读检查 BSP lump 完整性、实体字段、地面接触、武器净空、VPK 覆盖和控制台。
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

from srctools import Vec
from srctools.bsp import BSP as BSPFile
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP = MAPS / "campaign" / "island_c1.bsp"
BASE = MAPS / "r137_island_c1_wet_deck_baseline_20261128-2154" / "island_c1.bsp"
PACK = MAPS / "island_campaign.vpk"
BASE_PACK = MAPS / "r137_island_c1_wet_deck_baseline_20261128-2154" / "island_campaign.vpk"
LOG = ROOT / "reports" / "r137_island_c1_final_console.log"
OUT = ROOT / "reports" / "r137_island_c1_final_audit.json"
LH, ENT, PAK = 12, 0, 40


def sha(data: bytes) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def file_sha(path: Path) -> str:
    """文件 SHA256。"""
    return sha(path.read_bytes())


def entity_dicts(data: bytes) -> list[dict[str, str]]:
    """解析 BSP ENTITIES 的扁平实体字典。"""
    text = data.decode("utf-8", "replace")
    rows = []
    for body in re.findall(r"\{[^{}]*\}", text):
        row = dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', body))
        if row:
            rows.append(row)
    return rows


def floor_at(bsp: BSP, x: float, y: float, z_start: float):
    """复用 R115 的射线逻辑，返回最高可承接面。"""
    # 直接 import 会触发其模块级 VPK 读取；这里保留最小实现，避免重复加载大包。
    from r115_island_c1_ground_audit import floor_at as impl
    return impl(bsp, x, y, z_start)


def main() -> None:
    """执行全部审计并写 JSON。"""
    base_raw = BASE.read_bytes()
    raw = BSP.read_bytes()
    bsp_file = BSPFile(BSP)
    bsp_file.read()
    hb = [struct.unpack_from("<iiii", base_raw, LH + i * 16) for i in range(64)]
    hf = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = hb[ENT][0], hb[ENT][1]
    pak_off, pak_len = hb[PAK][0], hb[PAK][1]
    new_ent_off, new_ent_len = hf[ENT][0], hf[ENT][1]
    new_pak_off = hf[PAK][0]

    lumps_equal = True
    for i in range(64):
        if i in (ENT, PAK):
            continue
        bo, bl = hb[i][0], hb[i][1]
        fo, fl = hf[i][0], hf[i][1]
        if bl and bo >= pak_off:
            if fo != bo + new_ent_len or fl != bl or raw[fo:fo + fl] != base_raw[bo:bo + bl]:
                lumps_equal = False
        elif fo != bo or fl != bl or raw[fo:fo + fl] != base_raw[bo:bo + bl]:
            lumps_equal = False
    pak_equal = raw[new_pak_off:new_pak_off + pak_len] == base_raw[pak_off:pak_off + pak_len]
    ent_prefix_equal = raw[new_ent_off:new_ent_off + 4096] == base_raw[ent_off:ent_off + 4096]
    size_ok = len(raw) == len(base_raw) + new_ent_len

    rows = entity_dicts(raw[new_ent_off:new_ent_off + new_ent_len])
    by_name = {r.get("targetname"): r for r in rows if r.get("targetname")}
    lantern = by_name.get("r137_evac_lantern", {})
    glow = by_name.get("r137_lantern_glow", {})
    light = by_name.get("r137_lantern_light", {})
    weapon_origins = []
    for r in rows:
        if r.get("classname", "").startswith("weapon_") and r.get("origin"):
            try:
                weapon_origins.append((r["classname"], tuple(float(v) for v in r["origin"].split())))
            except ValueError:
                pass

    lx, ly, lz = (float(v) for v in lantern.get("origin", "0 0 0").split())
    # 油灯 hull 12.26×12.26，保守按 8 单位半宽检查。
    overlaps = []
    for cls, (wx, wy, wz) in weapon_origins:
        if abs(wx - lx) < 28 and abs(wy - ly) < 28 and abs(wz - lz) < 80:
            overlaps.append(cls)
    floor = floor_at(bsp_file, lx, ly, 794.03)
    floor_value = round(floor[0], 2) if floor else None

    pack = VPK(PACK)
    names = list(pack.filenames())
    base_pack = VPK(BASE_PACK)
    base_names = list(base_pack.filenames())
    base_digest = {n: sha(base_pack[n].read())[:16] for n in base_names}
    changed = [n for n in sorted(names) if base_digest.get(n) != sha(pack[n].read())[:16]]
    pack_c1_sha = file_sha(PACK)
    game_pack_sha = file_sha(GAME / "addons" / "island_campaign.vpk")
    pack_bsp_sha = sha(pack["maps/island_c1.bsp"].read())
    bsp_sha = file_sha(BSP)

    log = LOG.read_text(encoding="utf-8", errors="ignore")
    patterns = {
        "Map: island_c1": "map_load",
        "This map is not final": "not_final",
        "missing stringtable dictionary": "missing_dct",
        "Invalid counterterrorist spawnpoint": "invalid_spawn",
        "SCRIPT PERF WARNING": "script_perf",
        "Error reading material": "material_error",
        "Material not found": "material_not_found",
        "MapEntity": "map_entity",
        "CModelLoader": "cmodel_loader",
        "NULL model": "null_model",
        "not precached": "not_precached",
        "Engine Error": "engine_error",
        "No Steam logon": "steam_logon",
    }
    counts = {label: log.count(pat) for pat, label in patterns.items()}

    checks = {
        "size_equals_base_plus_ent": size_ok,
        "ent_offset_is_old_pak": new_ent_off == pak_off,
        "pak_offset_expected": new_pak_off == pak_off + new_ent_len,
        "pak_payload_equal": pak_equal,
        "other_lumps_payload_equal": lumps_equal,
        "old_ent_prefix_equal": ent_prefix_equal,
        "three_entities_present": all((lantern, glow, light)),
        "lantern_floor_contact": floor_value == 732.0,
        "lantern_not_floating": lz <= 732.5,
        "lantern_no_weapon_overlap": not overlaps,
        "pack_entries_191": len(names) == 191,
        "pack_source_game_match": pack_c1_sha == game_pack_sha,
        "pack_bsp_matches_source": pack_bsp_sha == bsp_sha,
        "only_c1_bsp_changed": changed == ["maps/island_c1.bsp"],
        "map_errors_zero": all(counts[k] == 0 for k in ("not_final", "missing_dct", "material_error", "material_not_found", "map_entity", "cmodel_loader", "null_model", "not_precached", "engine_error")),
        "map_loaded": counts["map_load"] >= 1,
    }
    result = {
        "round": "R137",
        "map": "island_c1",
        "target": "evac pallet oil lantern",
        "bsp": {
            "bytes": len(raw),
            "sha256": bsp_sha,
            "base_bytes": len(base_raw),
            "base_sha256": file_sha(BASE),
            "ent_offset": new_ent_off,
            "ent_length": new_ent_len,
            "pak_offset": new_pak_off,
            "pak_length": pak_len,
        },
        "entities": {
            "lantern": lantern,
            "glow": glow,
            "light": light,
            "floor_at_lantern": floor_value,
            "weapon_origins": weapon_origins,
            "weapon_overlap": overlaps,
        },
        "pack": {
            "entries": len(names),
            "bytes": PACK.stat().st_size,
            "sha256": pack_c1_sha,
            "game_sha256": game_pack_sha,
            "changed_vs_base": changed,
            "pack_bsp_sha256": pack_bsp_sha,
        },
        "console": counts,
        "checks": checks,
        "all_pass": all(checks.values()),
        "notes": [
            "暖光/光晕在最终默认截图中几乎不可见，只作为灯体环境细节交付。",
            "No Steam logon 是截图后的 Steam 掉线，不是地图错误。",
            "只注入 BSP 实体，未同步 VMF；从 VMF 重编译会丢失本轮油灯。",
        ],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
