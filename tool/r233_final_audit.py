# -*- coding: utf-8 -*-
"""R233 终版审计：wheat_c2 暴雨土路三处浅积水。"""
from __future__ import annotations

import hashlib
import json
import re
import struct
import sys
from pathlib import Path

from srctools.bsp import BSP as BSPFile, BSP_LUMPS
from srctools.vpk import VPK
from PIL import Image

sys.path.insert(0, str(Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")))
from r92_island_c3_groundfix import floor_at

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "wheat_c2.bsp"
VMF = ROOT / "maps" / "campaign" / "wheat_c2.vmf"
PACK = ROOT / "maps" / "wheat_campaign.vpk"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
GAME_BSP = GAME / "maps" / "wheat_c2.bsp"
GAME_PACK = GAME / "addons" / "wheat_campaign.vpk"
BACKUP = Path(r"D:\L4D2_Work\r233_wheat_c2_puddles_20261130-221611")
BASE_BSP = BACKUP / "wheat_c2.bsp"
LOG = ROOT / "reports" / "r233_wheat_c2_console.log"
OUT = ROOT / "reports" / "r233_wheat_c2_final_audit.json"
SHOT = ROOT / "reports" / "r233_wheat_c2_puddles_down2.png"
CROP = ROOT / "reports" / "r233_wheat_c2_puddle_crop.png"

EXPECTED = {
    "bsp_bytes": 15918824,
    "bsp_sha256": "50394A634EE39B9534390E05AD8ACDDF4769DC7457C949F560EA3FBACD779947",
    "vmf_bytes": 2801588,
    "entity_count": 1034,
    "static_prop_count": 1680,
    "pack_bytes": 112345156,
    "pack_sha256": "7EF8D4DF250DD4C06B9E82547B5DB081B6691849570F386A1A4BE2BCDA3F689F",
    "pack_entries": 202,
}
BASE = {"entities": 1031, "static_props": 1680, "bsp_sha256": "D3D5917E68B665A41D43DD26B9808C13B4A669CD03E811AEB60AAB7511E84B4D"}

PROPS = [
    {
        "name": "r233_wheat_c2_puddle_large",
        "model": "models/effects/urban_puddle_model03a.mdl",
        "origin": (6320.00, 6040.00, 521.05),
        "angles": (0.0, 12.0, 0.0),
        "scale": 0.80,
        "radius": 76.8,
        "min_z_offset": -0.005,
        "top_z_offset": 0.995,
    },
    {
        "name": "r233_wheat_c2_puddle_medium",
        "model": "models/effects/urban_puddle_model02a.mdl",
        "origin": (6255.00, 6125.00, 521.18),
        "angles": (0.0, -22.0, 0.0),
        "scale": 0.75,
        "radius": 48.0,
        "min_z_offset": -0.005,
        "top_z_offset": 0.995,
    },
    {
        "name": "r233_wheat_c2_puddle_small",
        "model": "models/effects/urban_puddle_model01a.mdl",
        "origin": (6390.00, 6150.00, 521.08),
        "angles": (0.0, 40.0, 0.0),
        "scale": 0.90,
        "radius": 28.8,
        "min_z_offset": -0.005,
        "top_z_offset": 0.995,
    },
]


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def ground_stats(origin: tuple[float, float, float], radius: float) -> dict:
    """采样中心与八方向地面高度。"""
    bsp = BSPFile(str(BSP))
    x, y, _ = origin
    pts = [
        (x, y), (x + radius, y), (x - radius, y), (x, y + radius), (x, y - radius),
        (x + radius * 0.7, y + radius * 0.7), (x - radius * 0.7, y + radius * 0.7),
        (x + radius * 0.7, y - radius * 0.7), (x - radius * 0.7, y - radius * 0.7),
    ]
    vals = []
    mats = []
    for px, py in pts:
        h = floor_at(bsp, px, py, 700, 450)
        if h:
            vals.append(round(h[0], 3))
            mats.append(h[1].replace("coord2map/", ""))
    return {"min": min(vals), "max": max(vals), "mean": round(sum(vals) / len(vals), 3),
            "materials": sorted(set(mats)), "samples": len(vals)}


def main() -> None:
    """生成终审 JSON。"""
    info = {
        "bytes": BSP.stat().st_size,
        "sha256": sha(BSP),
    }
    bsp = BSPFile(str(BSP))
    ents = list(bsp.ents.entities)
    info["entities"] = len(ents)
    info["static_props"] = len(list(bsp.props))

    # wheat_c2 部分 lump 有压缩，srctools 展开后比较会误报；这里按原始字节比较。
    raw_new = BSP.read_bytes()
    raw_old = BASE_BSP.read_bytes()
    h_new = [struct.unpack_from("<iiii", raw_new, 12 + i * 16) for i in range(64)]
    h_old = [struct.unpack_from("<iiii", raw_old, 12 + i * 16) for i in range(64)]
    lump_enum = list(BSP_LUMPS)
    changed_lumps = []
    for i in range(64):
        a, b = h_old[i], h_new[i]
        same = (
            raw_old[a[0]:a[0] + a[1]] == raw_new[b[0]:b[0] + b[1]]
            if a[1] and b[1] else True
        )
        if not same:
            changed_lumps.append(lump_enum[i].name)

    props = []
    for spec in PROPS:
        e = next((x for x in ents if x.get("targetname") == spec["name"]), None)
        count = sum(1 for x in ents if x.get("targetname") == spec["name"])
        gs = ground_stats(spec["origin"], spec["radius"])
        bottom = round(spec["origin"][2] + spec["min_z_offset"] * spec["scale"], 3)
        top = round(spec["origin"][2] + spec["top_z_offset"] * spec["scale"], 3)
        props.append({
            "name": spec["name"],
            "model": spec["model"],
            "origin": spec["origin"],
            "angles": spec["angles"],
            "scale": spec["scale"],
            "unique": count == 1 and e is not None,
            "values_ok": bool(
                e and e.get("classname") == "prop_dynamic_override"
                and e.get("model") == spec["model"]
                and e.get("origin") == f"{spec['origin'][0]:.2f} {spec['origin'][1]:.2f} {spec['origin'][2]:.2f}"
                and e.get("angles") == f"{spec['angles'][0]:.1f} {spec['angles'][1]:.1f} {spec['angles'][2]:.1f}"
                and e.get("solid") == "0"
            ),
            "ground": gs,
            "world_z": [bottom, top],
            "embed_vs_ground_max": round(gs["max"] - bottom, 3),
            "float_vs_ground_min": round(bottom - gs["min"], 3),
        })

    vmf = VMF.read_bytes()
    pack = VPK(str(PACK))
    log = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad = re.findall(
        r"This map is not final|missing stringtable dictionary|Error reading material|"
        r"Material not found|not precached|CModelLoader|MapEntity|Engine Error|Leak|"
        r"classname missing|Unable to load|Failed to load|Host_Error|model .* not found",
        log, re.I,
    )
    checks = {
        "bsp_bytes": info["bytes"] == EXPECTED["bsp_bytes"],
        "bsp_sha256": info["sha256"] == EXPECTED["bsp_sha256"],
        "vmf_bytes": len(vmf) == EXPECTED["vmf_bytes"],
        "vmf_has_all_props": all(vmf.count(p["name"].encode()) == 1 for p in PROPS),
        "entity_count": info["entities"] == EXPECTED["entity_count"],
        "static_prop_count": info["static_props"] == EXPECTED["static_prop_count"],
        "entity_delta": info["entities"] - BASE["entities"] == 3,
        "only_entities_changed": changed_lumps == ["ENTITIES"],
        "props_unique": all(p["unique"] for p in props),
        "props_values": all(p["values_ok"] for p in props),
        "props_on_road": all("wheat_r0ad" in p["ground"]["materials"] or "wheat_rut" in p["ground"]["materials"] for p in props),
        "props_not_floating": all(p["float_vs_ground_min"] <= 0.20 for p in props),
        "pack_bytes": PACK.stat().st_size == EXPECTED["pack_bytes"],
        "pack_sha256": sha(PACK) == EXPECTED["pack_sha256"],
        "pack_entries": len(list(pack.filenames())) == EXPECTED["pack_entries"],
        "pack_bsp_matches": hashlib.sha256(pack["maps/wheat_c2.bsp"].read()).hexdigest().upper()
        == EXPECTED["bsp_sha256"],
        "game_loose_matches": sha(GAME_BSP) == EXPECTED["bsp_sha256"],
        "game_pack_matches": sha(GAME_PACK) == EXPECTED["pack_sha256"],
        "console_nonempty": len(log.encode("utf-8")) > 0,
        "map_line": len(re.findall(r"^Map: wheat_c2$", log, re.M)) >= 1,
        "no_bad_lines": not bad,
        "shot_exists": SHOT.exists(),
        "crop_exists": CROP.exists(),
    }
    result = {
        "round": "R233",
        "map": "wheat_c2",
        "change": "暴雨土路三处浅积水",
        "source": info,
        "baseline": BASE,
        "vmf": {"bytes": len(vmf), "sha256": hashlib.sha256(vmf).hexdigest().upper()},
        "props": props,
        "pack": {"bytes": PACK.stat().st_size, "sha256": sha(PACK),
                 "entries": len(list(pack.filenames())), "game_sha256": sha(GAME_PACK)},
        "changed_lumps": changed_lumps,
        "console": {"bytes": LOG.stat().st_size, "text_bytes": len(log.encode("utf-8")),
                    "bad_lines": bad},
        "images": {"shot": str(SHOT), "crop": str(CROP)},
        "checks": checks,
        "all_pass": all(checks.values()),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
