# -*- coding: utf-8 -*-
"""R251：skyscraper_c2 屋顶检修台最终对账。

核对：
1. VMF 新几何/灯具/静态道具/动态道具数量；
2. 新 BSP 是否保留旧 BSP 独有的 r128_manhole，是否含新 AC/街灯；
3. 新 BSP PAK 是否保留 DCT 与 city_asphalt_c3.vmt；
4. 游戏内 loose BSP 是否与工程 campaign BSP 一致；
5. 旧 NAV 头仍是旧 bsp_size（记录为待办，不伪造已重建）。
"""
from __future__ import annotations

import hashlib
import json
import struct
from collections import Counter
from pathlib import Path

from srctools.bsp import BSP as BSPFile
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r251_skyscraper_c2_roofdeck_20261201-131044")
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
GAME_BSP = GAME / "maps" / "skyscraper_c2.bsp"
GAME_NAV = GAME / "maps" / "skyscraper_c2.nav"
OLD_BSP = BACKUP / "game_skyscraper_c2_pre.bsp"
OUT = ROOT / "reports" / "r251_skyscraper_c2_final_audit.json"


def sha_bytes(data: bytes) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def sha(path: Path) -> str:
    """文件 SHA256 大写。"""
    return sha_bytes(path.read_bytes())


def ent_key(e) -> tuple:
    """点实体对账键。"""
    def get(k: str) -> str:
        try:
            return str(e[k])
        except Exception:
            return ""
    origin = get("origin")
    try:
        xyz = tuple(round(float(v), 2) for v in origin.split())
    except Exception:
        xyz = origin
    return (get("classname").lower(), get("model").lower(), xyz, get("targetname"))


def prop_key(p) -> tuple:
    """静态道具对账键。"""
    if hasattr(p, "origin"):
        origin = tuple(round(float(v), 2) for v in p.origin)
        model = p.model
    else:
        origin = tuple(round(float(v), 2) for v in str(p.get("origin", "0 0 0")).split())
        model = p.get("model", "")
    return (str(model).lower(), origin)


def row_ent(e) -> dict:
    """实体摘要。"""
    return {
        "classname": str(e.get("classname", "")),
        "targetname": str(e.get("targetname", "")),
        "model": str(e.get("model", "")),
        "origin": str(e.get("origin", "")),
    }


def main() -> int:
    """执行最终对账。"""
    vmf = VMF.parse(VMF_PATH)
    bsp = BSPFile(BSP_PATH)
    old_bsp = BSPFile(OLD_BSP)
    vmf_ents = list(vmf.entities)
    bsp_ents = list(bsp.ents.entities)
    old_ents = list(old_bsp.ents.entities)
    vmf_counts = Counter(str(e["classname"]) for e in vmf_ents if e.get("classname"))
    bsp_counts = Counter(str(e["classname"]) for e in bsp_ents if e.get("classname"))

    vmf_static = [e for e in vmf_ents if str(e.get("classname", "")) == "prop_static"]
    vmf_dynamic = [e for e in vmf_ents if str(e.get("classname", "")).startswith("prop_dynamic")]
    bsp_props = list(bsp.props)
    bsp_dynamic = [e for e in bsp_ents if str(e.get("classname", "")).startswith("prop_dynamic")]
    old_props = list(old_bsp.props)
    old_dynamic = [e for e in old_ents if str(e.get("classname", "")).startswith("prop_dynamic")]

    vmf_dyn_keys = {ent_key(e) for e in vmf_dynamic}
    bsp_dyn_keys = {ent_key(e) for e in bsp_dynamic}
    old_dyn_keys = {ent_key(e) for e in old_dynamic}
    vmf_static_keys = {prop_key(e) for e in vmf_static}
    bsp_prop_keys = {prop_key(p) for p in bsp_props}
    old_prop_keys = {prop_key(p) for p in old_props}

    manhole = [e for e in bsp_dynamic if str(e.get("targetname", "")) == "r128_manhole"]
    ac = [p for p in bsp_props if "air_conditioner001" in str(getattr(p, "model", ""))]
    lamp = [p for p in bsp_props if "street_lamp01" in str(getattr(p, "model", ""))]
    pak_names = bsp.pakfile.namelist() if bsp.pakfile else []
    dct = bsp.pakfile.read("stringtable_dictionary.dct") if bsp.pakfile and "stringtable_dictionary.dct" in pak_names else b""
    nav_raw = GAME_NAV.read_bytes()
    nav_bsp_size = struct.unpack_from("<I", nav_raw, 12)[0]

    audit = {
        "round": "R251",
        "map": "skyscraper_c2",
        "vmf": {
            "path": str(VMF_PATH),
            "bytes": VMF_PATH.stat().st_size,
            "sha256": sha(VMF_PATH),
            "entities": len(vmf_ents),
            "world_brush_entities": sum(1 for e in vmf_ents if getattr(e, "solids", None)),
            "world_solids": len(vmf.brushes),
            "static_props": len(vmf_static),
            "dynamic_props": len(vmf_dynamic),
            "func_detail": sum(1 for e in vmf_ents if str(e.get("classname", "")) == "func_detail"),
            "light": sum(1 for e in vmf_ents if str(e.get("classname", "")) == "light"),
            "class_counts": dict(vmf_counts.most_common()),
        },
        "bsp": {
            "path": str(BSP_PATH),
            "bytes": BSP_PATH.stat().st_size,
            "sha256": sha(BSP_PATH),
            "version": str(getattr(bsp, "version", "")),
            "entities": len(bsp_ents),
            "static_props": len(bsp_props),
            "dynamic_props": len(bsp_dynamic),
            "class_counts": dict(bsp_counts.most_common()),
            "pak_entries": pak_names,
            "dct_present": bool(dct),
            "dct_bytes": len(dct),
            "dct_sha256": sha_bytes(dct) if dct else "",
            "dct_paths_bsp": dct.count(b"maps/skyscraper_c2.bsp"),
            "dct_paths_nav": dct.count(b"maps/skyscraper_c2.nav"),
        },
        "restored_old_bsp_dynamic": {
            "old_bsp_dynamic_only": [row_ent(e) for e in old_dynamic if ent_key(e) not in vmf_dyn_keys],
            "new_bsp_dynamic_only": [row_ent(e) for e in bsp_dynamic if ent_key(e) not in vmf_dyn_keys],
            "vmf_dynamic_only": [row_ent(e) for e in vmf_dynamic if ent_key(e) not in bsp_dyn_keys],
            "manhole_in_new_bsp": [row_ent(e) for e in manhole],
        },
        "static": {
            "old_bsp_static_only": len([p for p in old_props if prop_key(p) not in bsp_prop_keys]),
            "new_bsp_static_only": len([p for p in bsp_props if prop_key(p) not in old_prop_keys]),
            "new_ac": [{"model": p.model, "origin": [round(float(v), 2) for v in p.origin]} for p in ac],
            "new_lamp": [{"model": p.model, "origin": [round(float(v), 2) for v in p.origin]} for p in lamp],
        },
        "install": {
            "game_bsp": str(GAME_BSP),
            "game_bsp_bytes": GAME_BSP.stat().st_size,
            "game_bsp_sha256": sha(GAME_BSP),
            "game_bsp_matches_campaign": sha(GAME_BSP) == sha(BSP_PATH),
            "game_nav": str(GAME_NAV),
            "game_nav_bytes": GAME_NAV.stat().st_size,
            "game_nav_sha256": sha(GAME_NAV),
            "nav_header_bsp_size": nav_bsp_size,
            "new_bsp_bytes": BSP_PATH.stat().st_size,
            "nav_header_matches_new_bsp": nav_bsp_size == BSP_PATH.stat().st_size,
            "game_addons_skyscraper_vpk": (GAME / "addons" / "skyscraper_campaign.vpk").exists(),
        },
        "flags": {
            "all_old_dynamic_restored": not [e for e in old_dynamic if ent_key(e) not in vmf_dyn_keys],
            "all_old_static_restored": not [p for p in old_props if prop_key(p) not in bsp_prop_keys],
            "brush_overlap_checked_by_patch": True,
            "dct_required_present": bool(dct),
            "nav_rebuilt": False,
        },
    }
    audit["pass"] = (
        audit["vmf"]["entities"] == 1858
        and audit["vmf"]["static_props"] == 668
        and audit["vmf"]["dynamic_props"] == 805
        and audit["vmf"]["func_detail"] == 37
        and audit["bsp"]["entities"] == 1153
        and audit["bsp"]["static_props"] == 668
        and audit["bsp"]["dynamic_props"] == 805
        and len(manhole) == 1
        and audit["static"]["old_bsp_static_only"] == 0
        and audit["flags"]["all_old_dynamic_restored"]
        and audit["flags"]["all_old_static_restored"]
        and audit["flags"]["dct_required_present"]
        and audit["install"]["game_bsp_matches_campaign"]
    )
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "vmf": audit["vmf"], "bsp": audit["bsp"], "restored": audit["restored_old_bsp_dynamic"],
        "static": audit["static"], "install": audit["install"], "flags": audit["flags"], "pass": audit["pass"],
    }, ensure_ascii=False, indent=2))
    return 0 if audit["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
