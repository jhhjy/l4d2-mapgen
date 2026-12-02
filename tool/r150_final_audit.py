# -*- coding: utf-8 -*-
"""R150 最终审计：maze_c2 出生室门外右侧白色旧垃圾箱。

检查 BSP 只改 ENT、实体字段、VMF/VPK 同步、console 无换关与错误、实拍白色像素跃升。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image
from srctools.bsp import BSP, BSP_LUMPS
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
REPORTS = ROOT / "reports"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = MAPS / "r150_maze_c2_dumpster_20261129-0443"
BASE_BSP = BACKUP / "maze_c2.bsp"
BASE_VPK = BACKUP / "maze_campaign.vpk"
FINAL_BSP = MAPS / "maze_c2.bsp"
FINAL_VMF = MAPS / "maze_c2.vmf"
FINAL_VPK = MAPS / "maze_campaign.vpk"
GAME_BSP = GAME / "maps" / "maze_c2.bsp"
GAME_VPK = GAME / "addons" / "maze_campaign.vpk"
CONSOLE = REPORTS / "r150_maze_c2_console.log"
BEFORE_IMG = REPORTS / "r143_maze_c2_before.png"
AFTER_IMG = REPORTS / "r150_maze_c2_dumpster_final.png"
OUT = REPORTS / "r150_maze_c2_final_audit.json"

EXPECT = {
    "base_bsp": "FE77B97E55F9D7DA3ED33640F63E46B5B4FFC21C23F8339B9C66380BDF93B693",
    "final_bsp": "066F7E0C8AAFE6DF28236A2E0A31B151EE8192696C580A9D20ECC807C274B75E",
    "base_vpk": "F3C8390E670F06C678AFD3F9DC6A329164BBB94050752082CF1981F3732CD8DD",
    "final_vpk": "EAD6AF7FBF91C34CED1FC7641A8D0582D18CCF9E4C5831FF594359F3A4FD66EB",
}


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
    """统计垃圾箱 ROI 的近白像素、亮像素与平均亮度。"""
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
        ("base_bsp", BASE_BSP, 14253916),
        ("final_bsp", FINAL_BSP, 14254272),
        ("base_vpk", BASE_VPK, 78763684),
        ("final_vpk", FINAL_VPK, 78764040),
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

    dumpsters = [e for e in final_ents if e.get("targetname") == "r150_maze_c2_dumpster"]
    check("dumpster_count_1", len(dumpsters) == 1, len(dumpsters))
    dumpster = dumpsters[0] if dumpsters else {}
    field_ok = (
        dumpster.get("classname") == "prop_dynamic_override"
        and dumpster.get("model") == "models/props_junk/dumpster_2.mdl"
        and norm_num(dumpster.get("origin", "")) == "1970.00 300.00 0.30"
        and norm_num(dumpster.get("angles", ""), 1) == "0.0 270.0 0.0"
        and dumpster.get("solid") == "2"
        and dumpster.get("skin") == "0"
    )
    check("dumpster_fields", field_ok,
          {k: dumpster.get(k) for k in ("classname", "model", "origin", "angles", "solid", "skin")})

    final_without = [dict(e.items()) for e in final_ents if e.get("targetname") != "r150_maze_c2_dumpster"]
    base_dicts = [dict(e.items()) for e in base_ents]
    check("other_entities_identical", final_without == base_dicts,
          {"final_without": len(final_without), "base": len(base_dicts)})

    # 活动 ENT 紧贴 PAK，记录布局；R143 遗留的旧 ENT 段保留，不在本轮清技术债。
    import struct
    raw = FINAL_BSP.read_bytes()
    h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
    ent_after = h[0]
    pak_after = h[40]
    check("ent_layout", ent_after[:2] == (12572792, 102440), ent_after)
    check("pak_layout", pak_after[:2] == (12675232, 1579037), pak_after)

    vmf_text = FINAL_VMF.read_text(encoding="utf-8", errors="replace")
    check("vmf_size", FINAL_VMF.stat().st_size == 1738491, FINAL_VMF.stat().st_size)
    check("vmf_dumpster", "r150_maze_c2_dumpster" in vmf_text
          and "models/props_junk/dumpster_2.mdl" in vmf_text
          and "prop_dynamic_override" in vmf_text)
    check("vmf_final_origin", "1970.00 300.00 0.30" in vmf_text)
    check("vmf_final_yaw", "0.0 270.0 0.0" in vmf_text)
    check("vmf_solid2", '"solid" "2"' in vmf_text)

    base_pack = VPK(str(BASE_VPK))
    final_pack = VPK(str(FINAL_VPK))
    names = sorted(final_pack.filenames())
    base_digests = {n: digest(base_pack[n].read()) for n in base_pack.filenames()}
    changed_entries = [n for n in names if base_digests.get(n) != digest(final_pack[n].read())]
    check("vpk_191_entries", len(names) == 191, len(names))
    check("vpk_only_maze_c2_changed", changed_entries == ["maps/maze_c2.bsp"], changed_entries)
    check("vpk_embedded_bsp_match", digest(final_pack["maps/maze_c2.bsp"].read()) == digest(FINAL_BSP.read_bytes()))

    text = CONSOLE.read_text(encoding="utf-8", errors="replace")
    patterns = {
        p: text.count(p)
        for p in (
            "Map: maze_c2",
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
    check("console_has_map", patterns["Map: maze_c2"] >= 1, patterns["Map: maze_c2"])
    check("console_spawned", patterns["MAZE_SPAWN_START"] >= 1, patterns["MAZE_SPAWN_START"])
    check("console_no_changelevel", patterns["Host_Changelevel"] == 0, patterns["Host_Changelevel"])
    bad = [
        k for k in patterns
        if k not in ("Map: maze_c2", "MAZE_SPAWN_START", "Host_NewGame", "Host_Changelevel",
                     "Invalid counterterrorist spawnpoint", "No Steam logon")
        and patterns[k] != 0
    ]
    check("console_no_errors", bad == [], bad)
    check("console_bytes", CONSOLE.stat().st_size == 6472, CONSOLE.stat().st_size)

    box = (600, 240, 790, 380)
    before = roi_near_white(BEFORE_IMG, box)
    after = roi_near_white(AFTER_IMG, box)
    check("screenshot_sizes", Image.open(BEFORE_IMG).size == (1280, 720)
          and Image.open(AFTER_IMG).size == (1280, 720))
    check("dumpster_white_pixel_jump",
          before["near_white"] <= 400 and after["near_white"] >= 900
          and after["near_white"] >= before["near_white"] + 700,
          {"before": before, "after": after})

    result = {
        "round": "R150",
        "map": "maze_c2",
        "change": "出生室门外右侧补白色旧垃圾箱（dumpster_2）",
        "entities": {"before": len(base_ents), "after": len(final_ents), "static_props": len(final.props)},
        "dumpster": {
            "targetname": "r150_maze_c2_dumpster",
            "classname": "prop_dynamic_override",
            "model": "models/props_junk/dumpster_2.mdl",
            "origin": "1970.00 300.00 0.30",
            "angles": "0.0 270.0 0.0",
            "solid": "2",
            "skin": "0",
            "hull": "(-27.43,-40.17,-0.25)..(26.37,40.17,54.13)",
            "note": "白色旧箱体；solid 6 在本图触发异常换关，改 solid 2 包围盒碰撞；yaw 270 展示长侧",
        },
        "failed_layouts": [
            {"solid": 6, "yaw": 0, "reason": "载入后立即 Host_Changelevel 到 maze_c3，未采用"},
            {"solid": 2, "yaw": 90, "reason": "测试中仍出现换关，未采用"},
            {"solid": 0, "yaw": 180, "reason": "手工改角度破坏 BSP 偏移，结果无效"},
        ],
        "lumps": {"total": 64, "changed": changed, "only_entities": changed == [int(BSP_LUMPS.ENTITIES.value)]},
        "vpk": {
            "entries": len(names),
            "changed_vs_backup": changed_entries,
            "bytes": FINAL_VPK.stat().st_size,
            "sha256": EXPECT["final_vpk"],
        },
        "vmf": {"bytes": FINAL_VMF.stat().st_size, "entity": "r150_maze_c2_dumpster"},
        "console": {"bytes": CONSOLE.stat().st_size, "patterns": patterns, "errors_other_than_known": bad},
        "visual": {
            "before_image": str(BEFORE_IMG),
            "after_image": str(AFTER_IMG),
            "roi": list(box),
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
