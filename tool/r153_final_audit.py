# -*- coding: utf-8 -*-
"""R153 最终审计：maze_c2 后院 R150 垃圾箱后侧黄色移动发电机。

校验 BSP 仅新增 ENTITIES、游戏源/包/loose 同步、VMF 可重编译、
console 无换关/错误，以及同机位前后图中发电机灯架的亮部跃升。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from PIL import Image
from srctools.bsp import BSP, BSP_LUMPS
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
REPORTS = ROOT / "reports"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = MAPS / "r153_maze_c2_handtruck_20261129-0555"
BASE_BSP = BACKUP / "maze_c2.bsp"
BASE_VPK = BACKUP / "maze_campaign.vpk"
FINAL_BSP = MAPS / "maze_c2.bsp"
FINAL_VMF = MAPS / "maze_c2.vmf"
FINAL_VPK = MAPS / "maze_campaign.vpk"
GAME_BSP = GAME / "maps" / "maze_c2.bsp"
GAME_VPK = GAME / "addons" / "maze_campaign.vpk"
CONSOLE = REPORTS / "r153_maze_c2_console.log"
BEFORE_IMG = REPORTS / "r153_maze_c2_generator_before.png"
AFTER_IMG = REPORTS / "r153_maze_c2_generator_final.png"
CROP_IMG = REPORTS / "r153_maze_c2_generator_crop.png"
OUT = REPORTS / "r153_maze_c2_generator_final_audit.json"

EXPECT = {
    "base_bsp": "066F7E0C8AAFE6DF28236A2E0A31B151EE8192696C580A9D20ECC807C274B75E",
    "final_bsp": "9D36AA73D5C4AAAD63FC6DCCD22B6184B48069AF18CA7DEEED9DD4771DFE1573",
    "base_vpk": "CD29678E50AFFB44031FA73A95CAF52FBFB0A95D23A7D6EF187336DEC64CD688",
    "final_vpk": "449C897A3737762F803D178620346921AB4982F74E9535CE19EC9380A629CC86",
}
BOX = (580, 120, 780, 270)


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容摘要前 16 位。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def norm(value: str, digits: int = 2) -> str:
    """归一 origin/angles 数字。"""
    return " ".join(f"{float(x):.{digits}f}" for x in value.split())


def roi_stats(path: Path, box: tuple[int, int, int, int]) -> dict[str, object]:
    """统计发电机 ROI 的近白、亮像素、黄色与平均亮度。"""
    img = Image.open(path).convert("RGB").crop(box)
    px = list(img.getdata())
    return {
        "box": list(box),
        "total": len(px),
        "near_white": sum(1 for r, g, b in px if r >= 150 and g >= 150 and b >= 135 and max(r, g, b) - min(r, g, b) <= 35),
        "bright": sum(1 for r, g, b in px if (r + g + b) / 3 >= 100),
        "yellow": sum(1 for r, g, b in px if r >= 120 and g >= 90 and b <= 90 and r >= b + 30),
        "mean": round(sum(r + g + b for r, g, b in px) / (3 * len(px)), 2),
    }


def main() -> None:
    """执行审计并写 JSON。"""
    checks: list[dict[str, object]] = []

    def check(name: str, ok: bool, detail: object = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    for key, path, size in [
        ("base_bsp", BASE_BSP, 14254272),
        ("final_bsp", FINAL_BSP, 14254660),
        ("base_vpk", BASE_VPK, 78764788),
        ("final_vpk", FINAL_VPK, 78765176),
    ]:
        check(f"{key}_exists", path.exists())
        check(f"{key}_size", path.stat().st_size == size, path.stat().st_size)
        check(f"{key}_sha", sha(path) == EXPECT[key], sha(path))
    check("game_bsp_match", sha(GAME_BSP) == EXPECT["final_bsp"], sha(GAME_BSP))
    check("game_vpk_match", sha(GAME_VPK) == EXPECT["final_vpk"], sha(GAME_VPK))

    base = BSP(str(BASE_BSP))
    final = BSP(str(FINAL_BSP))
    base_lumps = {int(k.value): v for k, v in base.lumps.items()}
    final_lumps = {int(k.value): v for k, v in final.lumps.items()}
    check("lump_count_64", len(base_lumps) == 64 and len(final_lumps) == 64)
    changed = [int(enum.value) for enum, lump in base.lumps.items() if lump.data != final.lumps[enum].data]
    check("only_entities_lump_changed", changed == [int(BSP_LUMPS.ENTITIES.value)], changed)
    check("other_63_lumps_byte_same", all(
        base_lumps[i].data == final_lumps[i].data for i in range(64) if i != int(BSP_LUMPS.ENTITIES.value)
    ))

    base_ents = base.ents.entities
    final_ents = final.ents.entities
    check("entity_count_plus_one", len(final_ents) == len(base_ents) + 1,
          {"before": len(base_ents), "after": len(final_ents)})
    check("static_props_unchanged", len(final.props) == len(base.props),
          {"before": len(base.props), "after": len(final.props)})

    gens = [e for e in final_ents if e.get("targetname") == "r153_maze_c2_generator"]
    check("generator_count_1", len(gens) == 1, len(gens))
    prop = gens[0] if gens else {}
    field_ok = (
        prop.get("classname") == "prop_dynamic_override"
        and prop.get("model") == "models/props_vehicles/floodlight_generator_pose01_static.mdl"
        and norm(prop.get("origin", "")) == "1970.00 390.00 0.70"
        and norm(prop.get("angles", ""), 1) == "0.0 180.0 0.0"
        and prop.get("solid") == "0"
        and prop.get("skin") == "0"
    )
    check("generator_fields", field_ok,
          {k: prop.get(k) for k in ("classname", "model", "origin", "angles", "solid", "skin")})
    check("no_leftover_handtruck", not any(e.get("targetname") == "r153_maze_c2_handtruck" for e in final_ents))

    final_without = [dict(e.items()) for e in final_ents if e.get("targetname") != "r153_maze_c2_generator"]
    base_dicts = [dict(e.items()) for e in base_ents]
    check("other_entities_identical", final_without == base_dicts,
          {"final_without": len(final_without), "base": len(base_dicts)})

    raw = FINAL_BSP.read_bytes()
    h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
    check("ent_layout", h[0][:2] == (12572792, 102828), h[0])
    check("pak_layout", h[40][:2] == (12675620, 1579037), h[40])

    vmf_text = FINAL_VMF.read_text(encoding="utf-8", errors="replace")
    check("vmf_size", FINAL_VMF.stat().st_size == 1738916, FINAL_VMF.stat().st_size)
    check("vmf_generator", "r153_maze_c2_generator" in vmf_text
          and "models/props_vehicles/floodlight_generator_pose01_static.mdl" in vmf_text
          and "prop_dynamic_override" in vmf_text)
    check("vmf_final_origin", "1970.00 390.00 0.70" in vmf_text)
    check("vmf_final_angles", "0.0 180.0 0.0" in vmf_text)
    check("vmf_solid0", '"solid" "0"' in vmf_text)

    base_pack = VPK(str(BASE_VPK))
    final_pack = VPK(str(FINAL_VPK))
    names = sorted(final_pack.filenames())
    base_digests = {n: digest(base_pack[n].read()) for n in base_pack.filenames()}
    changed_entries = [n for n in names if base_digests.get(n) != digest(final_pack[n].read())]
    check("vpk_191_entries", len(names) == 191, len(names))
    check("vpk_only_maze_c2_changed", changed_entries == ["maps/maze_c2.bsp"], changed_entries)
    check("vpk_embedded_bsp_match", digest(final_pack["maps/maze_c2.bsp"].read()) == digest(FINAL_BSP.read_bytes()))

    text = CONSOLE.read_text(encoding="utf-8", errors="replace")
    patterns = {p: text.count(p) for p in (
        "Map: maze_c2", "MAZE_SPAWN_START", "Host_NewGame", "Host_Changelevel",
        "This map is not final", "missing stringtable dictionary", "Error reading material",
        "Material not found", "not precached", "CModelLoader", "MapEntity", "Engine Error",
        "Leak", "classname missing", "Invalid counterterrorist spawnpoint", "No Steam logon",
    )}
    check("console_has_map", patterns["Map: maze_c2"] >= 1, patterns["Map: maze_c2"])
    check("console_spawned", patterns["MAZE_SPAWN_START"] >= 1, patterns["MAZE_SPAWN_START"])
    check("console_no_changelevel", patterns["Host_Changelevel"] == 0, patterns["Host_Changelevel"])
    bad = [k for k in patterns if k not in (
        "Map: maze_c2", "MAZE_SPAWN_START", "Host_NewGame", "Host_Changelevel",
        "Invalid counterterrorist spawnpoint", "No Steam logon",
    ) and patterns[k] != 0]
    check("console_no_errors", bad == [], bad)
    check("console_bytes", CONSOLE.stat().st_size == 6473, CONSOLE.stat().st_size)

    before = roi_stats(BEFORE_IMG, BOX)
    after = roi_stats(AFTER_IMG, BOX)
    check("screenshot_sizes", Image.open(BEFORE_IMG).size == (1280, 720)
          and Image.open(AFTER_IMG).size == (1280, 720))
    check("generator_white_pixel_jump",
          before["near_white"] <= 300 and after["near_white"] >= 1000
          and after["near_white"] >= before["near_white"] + 800,
          {"before": before, "after": after})
    check("generator_bright_mean_jump",
          before["bright"] <= 8500 and after["bright"] >= 8800
          and after["mean"] >= before["mean"] + 5,
          {"before": before, "after": after})
    check("crop_exists", CROP_IMG.exists() and Image.open(CROP_IMG).size == (540, 600), CROP_IMG.stat().st_size)

    result = {
        "round": "R153",
        "map": "maze_c2",
        "change": "R150 垃圾箱后侧补黄色移动发电机（floodlight_generator_pose01_static）",
        "entities": {"before": len(base_ents), "after": len(final_ents), "static_props": len(final.props)},
        "generator": {
            "targetname": "r153_maze_c2_generator",
            "classname": "prop_dynamic_override",
            "model": "models/props_vehicles/floodlight_generator_pose01_static.mdl",
            "origin": "1970.00 390.00 0.70",
            "angles": "0.0 180.0 0.0",
            "solid": "0",
            "skin": "0",
            "hull": "(-30.90,-58.61,-0.63)..(30.82,88.47,194.95)",
            "note": "纯视觉、无碰撞；机身下部被 R150 垃圾箱遮挡，灯架/灯头从箱体上方可见",
        },
        "failed_candidates": [
            {"model": "models/props/cs_assault/handtruck.mdl", "classnames": ["prop_dynamic_override", "prop_dynamic"], "reason": "两种 classname 均不渲染，已放弃"},
            {"origin": "1970,430,0.70", "reason": "移动灯架后侧落点扫到出口链，触发 Host_Changelevel，已回退"},
        ],
        "lumps": {"total": 64, "changed": changed, "only_entities": changed == [int(BSP_LUMPS.ENTITIES.value)]},
        "vpk": {
            "entries": len(names),
            "changed_vs_backup": changed_entries,
            "bytes": FINAL_VPK.stat().st_size,
            "sha256": EXPECT["final_vpk"],
        },
        "vmf": {"bytes": FINAL_VMF.stat().st_size, "entity": "r153_maze_c2_generator"},
        "console": {"bytes": CONSOLE.stat().st_size, "patterns": patterns, "errors_other_than_known": bad},
        "visual": {
            "before_image": str(BEFORE_IMG),
            "after_image": str(AFTER_IMG),
            "roi": list(BOX),
            "before_near_white": before["near_white"],
            "after_near_white": after["near_white"],
            "before_bright": before["bright"],
            "after_bright": after["bright"],
            "before_mean": before["mean"],
            "after_mean": after["mean"],
        },
        "checks": checks,
        "passed": sum(1 for c in checks if c["ok"]),
        "total": len(checks),
        "all_pass": all(c["ok"] for c in checks),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("passed", "total", "all_pass", "entities", "lumps", "vpk", "visual", "console")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
