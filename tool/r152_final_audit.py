# -*- coding: utf-8 -*-
"""R152 最终审计：maze_alone 出口牌下方右墙红色灭火器。

检查 BSP 只改 ENTITIES、实体字段、VMF/VPK 同步、console 无换关/错误、
以及同机位前后实拍中灭火器红色/亮像素跃升。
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
BACKUP = MAPS / "r152_maze_alone_extinguisher_20261129-0537"
BASE_BSP = BACKUP / "maze_alone.bsp"
BASE_VPK = BACKUP / "maze_campaign.vpk"
FINAL_BSP = MAPS / "maze_alone.bsp"
FINAL_VMF = MAPS / "maze_alone.vmf"
FINAL_VPK = MAPS / "maze_campaign.vpk"
GAME_BSP = GAME / "maps" / "maze_alone.bsp"
GAME_VPK = GAME / "addons" / "maze_campaign.vpk"
CONSOLE = REPORTS / "r152_maze_alone_console.log"
BEFORE_IMG = REPORTS / "r152_maze_alone_extinguisher_before_up.png"
AFTER_IMG = REPORTS / "r152_maze_alone_extinguisher_final.png"
OUT = REPORTS / "r152_maze_alone_final_audit.json"

EXPECT = {
    "base_bsp": "04EC602AA4414FE9A83D7E8A31EA124CBC258296A74B230AC7CFDA9311B853FA",
    "final_bsp": "497DECF1AD33C6C3B84ABF07004EDEA4179E65266E544C5B9DDFCD6B0C2D3CFB",
    "base_vpk": "7A7983458AED880A7B55A1166B2C08DCC90D415B4245038B98D8A1DB4B4559CD",
    "final_vpk": "CD29678E50AFFB44031FA73A95CAF52FBFB0A95D23A7D6EF187336DEC64CD688",
}
BOX = (810, 220, 900, 340)


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容摘要前 16 位。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def norm_num(value: str, digits: int = 2) -> str:
    """归一 origin/angles 数字。"""
    return " ".join(f"{float(x):.{digits}f}" for x in value.split())


def roi_stats(path: Path, box: tuple[int, int, int, int]) -> dict[str, object]:
    """统计灭火器 ROI 的红像素、近白像素、亮像素与平均亮度。"""
    img = Image.open(path).convert("RGB").crop(box)
    px = list(img.getdata())
    red = sum(1 for r, g, b in px if r >= 110 and g <= 90 and b <= 90 and r >= g + 25)
    white = sum(1 for r, g, b in px if r >= 155 and g >= 155 and b >= 145 and max(r, g, b) - min(r, g, b) <= 20)
    bright = sum(1 for r, g, b in px if (r + g + b) / 3 >= 100)
    return {
        "box": list(box),
        "total": len(px),
        "red": red,
        "near_white": white,
        "bright": bright,
        "mean": round(sum(r + g + b for r, g, b in px) / (3 * len(px)), 2),
    }


def main() -> None:
    """执行审计并写 JSON。"""
    checks: list[dict[str, object]] = []

    def check(name: str, ok: bool, detail: object = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    for key, path, size in [
        ("base_bsp", BASE_BSP, 14243815),
        ("final_bsp", FINAL_BSP, 14244183),
        ("base_vpk", BASE_VPK, 78764420),
        ("final_vpk", FINAL_VPK, 78764788),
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
    changed = [
        int(enum.value)
        for enum, lump in base.lumps.items()
        if lump.data != final.lumps[enum].data
    ]
    check("only_entities_lump_changed", changed == [int(BSP_LUMPS.ENTITIES.value)], changed)
    check("other_63_lumps_byte_same", all(
        base_lumps[i].data == final_lumps[i].data
        for i in range(64)
        if i != int(BSP_LUMPS.ENTITIES.value)
    ))

    base_ents = base.ents.entities
    final_ents = final.ents.entities
    check("entity_count_plus_one", len(final_ents) == len(base_ents) + 1,
          {"before": len(base_ents), "after": len(final_ents)})
    check("static_props_unchanged", len(final.props) == len(base.props),
          {"before": len(base.props), "after": len(final.props)})

    extinguishers = [e for e in final_ents if e.get("targetname") == "r152_maze_alone_extinguisher"]
    check("extinguisher_count_1", len(extinguishers) == 1, len(extinguishers))
    prop = extinguishers[0] if extinguishers else {}
    field_ok = (
        prop.get("classname") == "prop_dynamic_override"
        and prop.get("model") == "models/props/cs_office/fire_extinguisher.mdl"
        and norm_num(prop.get("origin", "")) == "2000.00 -1.20 34.00"
        and norm_num(prop.get("angles", ""), 1) == "0.0 270.0 0.0"
        and prop.get("solid") == "0"
        and prop.get("skin") == "0"
    )
    check("extinguisher_fields", field_ok,
          {k: prop.get(k) for k in ("classname", "model", "origin", "angles", "solid", "skin")})

    final_without = [dict(e.items()) for e in final_ents if e.get("targetname") != "r152_maze_alone_extinguisher"]
    base_dicts = [dict(e.items()) for e in base_ents]
    check("other_entities_identical", final_without == base_dicts,
          {"final_without": len(final_without), "base": len(base_dicts)})

    raw = FINAL_BSP.read_bytes()
    h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
    ent_after = h[0]
    pak_after = h[40]
    check("ent_layout", ent_after[:2] == (12588776, 76596), ent_after)
    check("pak_layout", pak_after[:2] == (12665372, 1578811), pak_after)

    vmf_text = FINAL_VMF.read_text(encoding="utf-8", errors="replace")
    check("vmf_size", FINAL_VMF.stat().st_size == 3310838, FINAL_VMF.stat().st_size)
    check("vmf_extinguisher", "r152_maze_alone_extinguisher" in vmf_text
          and "models/props/cs_office/fire_extinguisher.mdl" in vmf_text
          and "prop_dynamic_override" in vmf_text)
    check("vmf_final_origin", "2000.00 -1.20 34.00" in vmf_text)
    check("vmf_final_angles", "0.0 270.0 0.0" in vmf_text)
    check("vmf_solid0", '"solid" "0"' in vmf_text)

    base_pack = VPK(str(BASE_VPK))
    final_pack = VPK(str(FINAL_VPK))
    names = sorted(final_pack.filenames())
    base_digests = {n: digest(base_pack[n].read()) for n in base_pack.filenames()}
    changed_entries = [n for n in names if base_digests.get(n) != digest(final_pack[n].read())]
    check("vpk_191_entries", len(names) == 191, len(names))
    check("vpk_only_maze_alone_changed", changed_entries == ["maps/maze_alone.bsp"], changed_entries)
    check("vpk_embedded_bsp_match", digest(final_pack["maps/maze_alone.bsp"].read()) == digest(FINAL_BSP.read_bytes()))

    text = CONSOLE.read_text(encoding="utf-8", errors="replace")
    patterns = {
        p: text.count(p)
        for p in (
            "Map: maze_alone",
            "MAZE_SPAWN_START",
            "Host_NewGame",
            "Host_Changelevel",
            "This map is not final",
            "missing stringtable dictionary",
            "Error reading material",
            "Material not found",
            "not precached",
            "CModelLoader",
            "MapEntity",
            "Engine Error",
            "Leak",
            "classname missing",
            "Invalid counterterrorist spawnpoint",
            "No Steam logon",
        )
    }
    check("console_has_map", patterns["Map: maze_alone"] >= 1, patterns["Map: maze_alone"])
    check("console_spawned", patterns["MAZE_SPAWN_START"] >= 1, patterns["MAZE_SPAWN_START"])
    check("console_no_changelevel", patterns["Host_Changelevel"] == 0, patterns["Host_Changelevel"])
    bad = [
        k for k in patterns
        if k not in ("Map: maze_alone", "MAZE_SPAWN_START", "Host_NewGame", "Host_Changelevel",
                     "Invalid counterterrorist spawnpoint", "No Steam logon")
        and patterns[k] != 0
    ]
    check("console_no_errors", bad == [], bad)
    check("console_bytes", CONSOLE.stat().st_size == 6502, CONSOLE.stat().st_size)

    before = roi_stats(BEFORE_IMG, BOX)
    after = roi_stats(AFTER_IMG, BOX)
    check("screenshot_sizes", Image.open(BEFORE_IMG).size == (1280, 720)
          and Image.open(AFTER_IMG).size == (1280, 720))
    check("extinguisher_pixel_jump",
          before["red"] <= 5 and after["red"] >= 30 and after["red"] >= before["red"] + 30
          and before["bright"] <= 50 and after["bright"] >= 500 and after["bright"] >= before["bright"] + 500,
          {"before": before, "after": after})

    result = {
        "round": "R152",
        "map": "maze_alone",
        "change": "出口牌下方右墙补红色灭火器（cs_office/fire_extinguisher）",
        "entities": {"before": len(base_ents), "after": len(final_ents), "static_props": len(final.props)},
        "extinguisher": {
            "targetname": "r152_maze_alone_extinguisher",
            "classname": "prop_dynamic_override",
            "model": "models/props/cs_office/fire_extinguisher.mdl",
            "origin": "2000.00 -1.20 34.00",
            "angles": "0.0 270.0 0.0",
            "solid": "0",
            "skin": "0",
            "hull": "(-0.08,-5.51,-1.00)..(8.39,4.76,24.19)",
            "note": "墙面红色灭火器；位于 R142 EMERGENCY EXIT ONLY 出口牌下方，纯视觉、无碰撞",
        },
        "failed_layouts": [
            {"origin": "2000,-1.2,34", "reason": "首张默认视角俯视地面，截图看不到墙面；抬视角后正常"},
        ],
        "lumps": {"total": 64, "changed": changed, "only_entities": changed == [int(BSP_LUMPS.ENTITIES.value)]},
        "vpk": {
            "entries": len(names),
            "changed_vs_backup": changed_entries,
            "bytes": FINAL_VPK.stat().st_size,
            "sha256": EXPECT["final_vpk"],
        },
        "vmf": {"bytes": FINAL_VMF.stat().st_size, "entity": "r152_maze_alone_extinguisher"},
        "console": {"bytes": CONSOLE.stat().st_size, "patterns": patterns, "errors_other_than_known": bad},
        "visual": {
            "before_image": str(BEFORE_IMG),
            "after_image": str(AFTER_IMG),
            "roi": list(BOX),
            "before_red": before["red"],
            "after_red": after["red"],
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
