# -*- coding: utf-8 -*-
"""R151 最终审计：maze_c3 长走廊左侧泛光灯发电机拖车。

检查 BSP 只改 ENTITIES、实体字段、VMF/VPK 同步、console 无换关/错误、
以及同机位前后实拍中发电机白色像素跃升。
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
BACKUP = MAPS / "r151_maze_c3_generator_20261129-0527"
BASE_BSP = BACKUP / "maze_c3.bsp"
BASE_VPK = BACKUP / "maze_campaign.vpk"
FINAL_BSP = MAPS / "maze_c3.bsp"
FINAL_VMF = MAPS / "maze_c3.vmf"
FINAL_VPK = MAPS / "maze_campaign.vpk"
GAME_BSP = GAME / "maps" / "maze_c3.bsp"
GAME_VPK = GAME / "addons" / "maze_campaign.vpk"
CONSOLE = REPORTS / "r151_maze_c3_console.log"
BEFORE_IMG = REPORTS / "r151_maze_c3_generator_trial2.png"
AFTER_IMG = REPORTS / "r151_maze_c3_generator_final.png"
OUT = REPORTS / "r151_maze_c3_final_audit.json"

EXPECT = {
    "base_bsp": "1453C3D68C28EF9B3264551EBA80EAC58CD018B43D84C301F9E98F68F05E80A1",
    "final_bsp": "285D72750CD9A212AA5E6B02E764E03E1788228D53BABB69F1028C73CE57A5DB",
    "base_vpk": "EAD6AF7FBF91C34CED1FC7641A8D0582D18CCF9E4C5831FF594359F3A4FD66EB",
    "final_vpk": "7A7983458AED880A7B55A1166B2C08DCC90D415B4245038B98D8A1DB4B4559CD",
}
BOX = (500, 250, 630, 420)


def sha(path: Path) -> str:
    """文件 SHA256（大写）。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容摘要前 16 位。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def norm_num(value: str, digits: int = 2) -> str:
    """归一 origin/angles 数字。"""
    return " ".join(f"{float(x):.{digits}f}" for x in value.split())


def roi_near_white(path: Path, box: tuple[int, int, int, int]) -> dict[str, object]:
    """统计发电机 ROI 的近白像素、亮像素与平均亮度。"""
    img = Image.open(path).convert("RGB").crop(box)
    px = list(img.getdata())
    white = sum(1 for r, g, b in px if r >= 160 and g >= 160 and b >= 150 and max(r, g, b) - min(r, g, b) <= 18)
    bright = sum(1 for r, g, b in px if (r + g + b) / 3 >= 110)
    return {
        "box": list(box),
        "total": len(px),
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
        ("base_bsp", BASE_BSP, 14725074),
        ("final_bsp", FINAL_BSP, 14725454),
        ("base_vpk", BASE_VPK, 78764040),
        ("final_vpk", FINAL_VPK, 78764420),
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

    generators = [e for e in final_ents if e.get("targetname") == "r151_maze_c3_generator"]
    check("generator_count_1", len(generators) == 1, len(generators))
    generator = generators[0] if generators else {}
    field_ok = (
        generator.get("classname") == "prop_dynamic_override"
        and generator.get("model") == "models/props_vehicles/floodlight_generator_pose01_static.mdl"
        and norm_num(generator.get("origin", "")) == "1875.00 220.00 0.70"
        and norm_num(generator.get("angles", ""), 1) == "0.0 0.0 0.0"
        and generator.get("solid") == "2"
        and generator.get("skin") == "0"
    )
    check("generator_fields", field_ok,
          {k: generator.get(k) for k in ("classname", "model", "origin", "angles", "solid", "skin")})

    final_without = [dict(e.items()) for e in final_ents if e.get("targetname") != "r151_maze_c3_generator"]
    base_dicts = [dict(e.items()) for e in base_ents]
    check("other_entities_identical", final_without == base_dicts,
          {"final_without": len(final_without), "base": len(base_dicts)})

    raw = FINAL_BSP.read_bytes()
    h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
    ent_after = h[0]
    pak_after = h[40]
    check("ent_layout", ent_after[:2] == (13070119, 76580), ent_after)
    check("pak_layout", pak_after[:2] == (13146699, 1578755), pak_after)

    vmf_text = FINAL_VMF.read_text(encoding="utf-8", errors="replace")
    check("vmf_size", FINAL_VMF.stat().st_size == 3474482, FINAL_VMF.stat().st_size)
    check("vmf_generator", "r151_maze_c3_generator" in vmf_text
          and "models/props_vehicles/floodlight_generator_pose01_static.mdl" in vmf_text
          and "prop_dynamic_override" in vmf_text)
    check("vmf_final_origin", "1875.00 220.00 0.70" in vmf_text)
    check("vmf_final_angles", "0.0 0.0 0.0" in vmf_text)
    check("vmf_solid2", '"solid" "2"' in vmf_text)

    base_pack = VPK(str(BASE_VPK))
    final_pack = VPK(str(FINAL_VPK))
    names = sorted(final_pack.filenames())
    base_digests = {n: digest(base_pack[n].read()) for n in base_pack.filenames()}
    changed_entries = [n for n in names if base_digests.get(n) != digest(final_pack[n].read())]
    check("vpk_191_entries", len(names) == 191, len(names))
    check("vpk_only_maze_c3_changed", changed_entries == ["maps/maze_c3.bsp"], changed_entries)
    check("vpk_embedded_bsp_match", digest(final_pack["maps/maze_c3.bsp"].read()) == digest(FINAL_BSP.read_bytes()))

    text = CONSOLE.read_text(encoding="utf-8", errors="replace")
    patterns = {
        p: text.count(p)
        for p in (
            "Map: maze_c3",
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
    check("console_has_map", patterns["Map: maze_c3"] >= 1, patterns["Map: maze_c3"])
    check("console_spawned", patterns["MAZE_SPAWN_START"] >= 1, patterns["MAZE_SPAWN_START"])
    check("console_no_changelevel", patterns["Host_Changelevel"] == 0, patterns["Host_Changelevel"])
    bad = [
        k for k in patterns
        if k not in ("Map: maze_c3", "MAZE_SPAWN_START", "Host_NewGame", "Host_Changelevel",
                     "Invalid counterterrorist spawnpoint", "No Steam logon")
        and patterns[k] != 0
    ]
    check("console_no_errors", bad == [], bad)
    check("console_bytes", CONSOLE.stat().st_size == 6735, CONSOLE.stat().st_size)

    before = roi_near_white(BEFORE_IMG, BOX)
    after = roi_near_white(AFTER_IMG, BOX)
    check("screenshot_sizes", Image.open(BEFORE_IMG).size == (1280, 720)
          and Image.open(AFTER_IMG).size == (1280, 720))
    check("generator_white_pixel_jump",
          before["near_white"] <= 200 and after["near_white"] >= 800
          and after["near_white"] >= before["near_white"] + 700,
          {"before": before, "after": after})

    result = {
        "round": "R151",
        "map": "maze_c3",
        "change": "长走廊左侧补泛光灯发电机拖车（floodlight_generator_pose01_static）",
        "entities": {"before": len(base_ents), "after": len(final_ents), "static_props": len(final.props)},
        "generator": {
            "targetname": "r151_maze_c3_generator",
            "classname": "prop_dynamic_override",
            "model": "models/props_vehicles/floodlight_generator_pose01_static.mdl",
            "origin": "1875.00 220.00 0.70",
            "angles": "0.0 0.0 0.0",
            "solid": "2",
            "skin": "0",
            "hull": "(-30.895,-58.611,-0.626)..(30.815,88.469,194.948)",
            "note": "移动式泛光灯发电机拖车；给 R148 黄色泛光灯补电源来源；solid 2 包围盒碰撞",
        },
        "failed_layouts": [
            {"origin": "1875,220", "reason": "首版被旧 VPK 覆盖，游戏实际载入 R148 旧 BSP，未进画面"},
            {"origin": "1985,250", "reason": "同样被旧 VPK 覆盖，未进画面"},
            {"origin": "1920,200", "reason": "定位测试确认模型可渲染，但位于走廊正中，不采用"},
        ],
        "lumps": {"total": 64, "changed": changed, "only_entities": changed == [int(BSP_LUMPS.ENTITIES.value)]},
        "vpk": {
            "entries": len(names),
            "changed_vs_backup": changed_entries,
            "bytes": FINAL_VPK.stat().st_size,
            "sha256": EXPECT["final_vpk"],
        },
        "vmf": {"bytes": FINAL_VMF.stat().st_size, "entity": "r151_maze_c3_generator"},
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
