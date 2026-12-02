# -*- coding: utf-8 -*-
"""R114 最终审计：环境光重烘、BSP/VMF/DCT、console 与像素对照。"""
from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw
from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VMF_PATH = ROOT / "maps" / "campaign" / "metro_c3.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / "metro_c3.bsp"
GAME_BSP = GAME / "maps" / "metro_c3.bsp"
DCT_PATH = ROOT / "maps" / "r114_metro_c3_stringtable.dct"
CONSOLE = ROOT / "reports" / "r114_final_spawn_console.log"
BEFORE = ROOT / "reports" / "r114_before_spawn.png"
AFTER = ROOT / "reports" / "r114_final_spawn.png"
COMPARE = ROOT / "reports" / "r114_ambient_compare.png"
AUDIT = ROOT / "reports" / "r114_final_audit.json"


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def read_dct(path: Path) -> bytes:
    """从 BSP PAKFILE 读取 stringtable_dictionary.dct。"""
    bsp = BSP(str(path))
    pak = bytes(bsp.lumps[BSP_LUMPS.PAKFILE].data)
    with zipfile.ZipFile(__import__("io").BytesIO(pak)) as z:
        return z.read("stringtable_dictionary.dct")


def region_means(image: Image.Image) -> dict:
    """统计四个固定裁剪区的均值。"""
    regions = {
        "floor_center": (300, 400, 760, 650),
        "wall_center": (350, 120, 850, 330),
        "floor_right": (750, 520, 940, 650),
        "wall_right": (780, 200, 980, 380),
    }
    result = {}
    for name, box in regions.items():
        pixels = list(image.crop(box).getdata())
        mean = [round(sum(p[i] for p in pixels) / len(pixels), 1) for i in range(3)]
        result[name] = {
            "rgb": mean,
            "r_minus_b": round(mean[0] - mean[2], 1),
        }
    return result


def count_lines(path: Path, pattern: str) -> int:
    """按正则统计日志行数。"""
    if not path.exists():
        return 0
    return sum(1 for line in path.read_text(encoding="utf-8", errors="ignore").splitlines() if re.search(pattern, line))


vmf = VMF.parse(VMF_PATH)
bsp = BSP(str(BSP_PATH))
before = Image.open(BEFORE).convert("RGB")
after = Image.open(AFTER).convert("RGB")
compare = Image.new("RGB", (before.width, before.height * 2 + 80), (25, 25, 25))
compare.paste(before, (0, 40))
compare.paste(after, (0, before.height + 80))
draw = ImageDraw.Draw(compare)
draw.text((20, 12), "BEFORE  R114 metro_c3 spawn  ambient 100 112 126 240", fill=(235, 235, 235))
draw.text((20, before.height + 52), "AFTER  ambient 112 108 100 220  rebuilt", fill=(235, 235, 235))
compare.save(COMPARE)

ambient = [e for e in vmf.entities if e.get("classname") == "light_environment"]
if len(ambient) != 1:
    raise RuntimeError(f"light_environment 数量 {len(ambient)}")
ambient_ent = ambient[0]
targets = {}
for name in ("r89_metro_fill_b", "r89_metro_fill_d"):
    ents = [e for e in vmf.entities if e.get("targetname") == name]
    if len(ents) != 1:
        raise RuntimeError(f"{name} VMF 数量 {len(ents)}")
    targets[name] = {
        "origin": ents[0].get("origin"),
        "_light": ents[0].get("_light"),
        "brightness": ents[0].get("brightness"),
        "distance": ents[0].get("distance"),
    }

result = {
    "round": "R114",
    "map": "metro_c3",
    "change": "light_environment _ambient/_ambientHDR 100 112 126 240 -> 112 108 100 220; rebuilt BSP, dictionary preserved; experimental fill lights reverted",
    "why": "spawn floor/wall stayed cold blue; low fill color change measured only +0.6/255 R-B; ambient bounce was the persistent cool wash",
    "vmf": {
        "path": str(VMF_PATH),
        "bytes": VMF_PATH.stat().st_size,
        "sha256": sha(VMF_PATH.read_bytes()),
        "entities": len(vmf.entities),
        "ambient_light_environment": ambient_ent.get("_ambient"),
        "ambient_hdr": ambient_ent.get("_ambientHDR"),
        "main_light": ambient_ent.get("_light"),
        "targets": targets,
    },
    "bsp": {
        "source_path": str(BSP_PATH),
        "game_path": str(GAME_BSP),
        "bytes": BSP_PATH.stat().st_size,
        "sha256": sha(BSP_PATH.read_bytes()),
        "game_bytes": GAME_BSP.stat().st_size,
        "game_sha256": sha(GAME_BSP.read_bytes()),
        "source_game_match": sha(BSP_PATH.read_bytes()) == sha(GAME_BSP.read_bytes()),
        "entities": len(bsp.ents.entities),
        "static_props": len(bsp.props),
        "dct_bytes": len(read_dct(BSP_PATH)),
        "dct_sha256": sha(read_dct(BSP_PATH)),
        "dct_path_entries": {
            "maps/metro_c3.bsp": read_dct(BSP_PATH).count(b"maps/metro_c3.bsp"),
            "maps/metro_c3.nav": read_dct(BSP_PATH).count(b"maps/metro_c3.nav"),
        },
    },
    "dct": {
        "path": str(DCT_PATH),
        "bytes": DCT_PATH.stat().st_size,
        "sha256": sha(DCT_PATH.read_bytes()),
        "injected_from": str(ROOT / "maps" / "r114_metro_c3_light_rhythm_20261128-122938" / "game_metro_c3.bsp"),
    },
    "light_counts": {
        "vmf_by_class": {c: sum(1 for e in vmf.entities if e.get("classname") == c) for c in ("light", "light_spot", "light_dynamic", "light_environment", "env_projectedtexture")},
        "bsp_by_class": {c: sum(1 for e in bsp.ents.entities if e.get("classname") == c) for c in ("light", "light_spot", "light_dynamic", "light_environment", "env_projectedtexture")},
    },
    "compile": {
        "vbsp_seconds": 4,
        "vvis_fast_seconds": 6,
        "vrad_ldr_seconds": 64,
        "vrad_hdr_seconds": 67,
        "vvis_fast_average_clusters_visible": 2156,
        "vvis_fast_visdata_bytes": 5300143,
        "full_vvis": "aborted after >5 min in BasePortalVis; fast PVS kept",
        "vrad_leaf_ambient_ldr": "54736/65536 (83.5% VERY FULL)",
        "vrad_leaf_ambient_hdr": "54736/65536 (83.5% VERY FULL)",
        "vbsp_warnings": [
            "Fell out of small block heap!",
            "FindPortalSide: two brushes (7174, 7034) near (-1686,-3072,-194/-247)",
        ],
        "vrad_warnings": ["unknown light specifier type - (204 lines, existing-style lighting input; not fatal)"],
    },
    "console": {
        "path": str(CONSOLE),
        "bytes": CONSOLE.stat().st_size,
        "map_metro_c3": count_lines(CONSOLE, r"Map: metro_c3"),
        "not_final": count_lines(CONSOLE, r"This map is not final"),
        "missing_stringtable": count_lines(CONSOLE, r"missing stringtable dictionary"),
        "invalid_spawnpoints": count_lines(CONSOLE, r"Invalid counterterrorist spawnpoint"),
        "script_perf_warnings": count_lines(CONSOLE, r"SCRIPT PERF WARNING"),
        "error_reading_material": count_lines(CONSOLE, r"Error reading material"),
        "material_not_found": count_lines(CONSOLE, r"Material not found"),
        "no_steam_logon": count_lines(CONSOLE, r"No Steam logon"),
        "leak": count_lines(CONSOLE, r"Leak"),
        "error_word": count_lines(CONSOLE, r"\bERROR\b"),
    },
    "pixels": {
        "before_path": str(BEFORE),
        "before_bytes": BEFORE.stat().st_size,
        "before_sha256": sha(BEFORE.read_bytes()),
        "after_path": str(AFTER),
        "after_bytes": AFTER.stat().st_size,
        "after_sha256": sha(AFTER.read_bytes()),
        "region_before": region_means(before),
        "region_after": region_means(after),
        "compare_path": str(COMPARE),
        "compare_bytes": COMPARE.stat().st_size,
        "compare_sha256": sha(COMPARE.read_bytes()),
    },
    "pack": {
        "metro_campaign_vpk": "none; metro_c1/c2/c3 load loose BSP in left4dead2/maps",
    },
}
AUDIT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
