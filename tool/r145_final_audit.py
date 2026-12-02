# -*- coding: utf-8 -*-
"""R145 最终审计：island_c2 出生安全屋西墙白毛巾架。

检查：
1. 64 个 BSP lump 只允许 ENTITIES 变化；
2. 实体数 +1，static props 不变，新增实体字段正确；
3. VMF 同步实体；
4. VPK 191 条只变 maps/island_c2.bsp，游戏副本同哈希；
5. console 无材质/模型/MapEntity/Engine Error/Leak；
6. 截图毛巾区域近白像素从 28 跳到 3789、平均亮度 53→126。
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
BACKUP = MAPS / "r145_island_c2_towelrack_20261129-0306"
BASE_BSP = BACKUP / "island_c2.bsp"
BASE_VPK = BACKUP / "island_campaign.vpk"
FINAL_BSP = MAPS / "campaign" / "island_c2.bsp"
FINAL_VMF = MAPS / "campaign" / "island_c2.vmf"
FINAL_VPK = MAPS / "island_campaign.vpk"
GAME_BSP = GAME / "maps" / "island_c2.bsp"
GAME_VPK = GAME / "addons" / "island_campaign.vpk"
CONSOLE = REPORTS / "r145_island_c2_console.log"
BEFORE_IMG = REPORTS / "r145_island_c2_before.png"
AFTER_IMG = REPORTS / "r145_island_c2_towelrack.png"
OUT = REPORTS / "r145_island_c2_final_audit.json"

EXPECT = {
    "base_bsp": "A8B1E03672FD6A469A3E1DF32672EFA565462D4C7FDE1CD2E040F14C58FE0C14",
    "final_bsp": "D655CE0A08648B7A2AB9EC19CB20427AEA8750CD0E548E8358F36665BDD4443F",
    "base_vpk": "D5421CB70F65E319666D9BDB78542867869E81F7C37956EDD4FFB97E0F1E3212",
    "final_vpk": "8F95580565488BB116A2A3572BB92982658F95C10425568170596970ED92E82B",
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


def color_counts(path: Path, box: tuple[int, int, int, int]) -> dict[str, object]:
    """统计毛巾架区域的近白像素与平均亮度。"""
    img = Image.open(path).convert("RGB").crop(box)
    px = list(img.getdata())
    white = sum(1 for r, g, b in px if r >= 170 and g >= 165 and b >= 155)
    bright = sum(1 for r, g, b in px if (r + g + b) / 3 >= 110)
    return {
        "box": list(box),
        "total": len(px),
        "near_white": white,
        "bright": bright,
        "white_ratio": round(white / len(px), 4),
        "mean": round(sum(r + g + b for r, g, b in px) / (3 * len(px)), 2),
    }


def main() -> None:
    """执行审计并写 JSON。"""
    checks: list[dict[str, object]] = []

    def check(name: str, ok: bool, detail: object = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    for key, path, size in [
        ("base_bsp", BASE_BSP, 11737136),
        ("final_bsp", FINAL_BSP, 11869196),
        ("base_vpk", BASE_VPK, 103539817),
        ("final_vpk", FINAL_VPK, 103671877),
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

    racks = [e for e in final_ents if e.get("targetname") == "r145_island_c2_towelrack"]
    check("towelrack_count_1", len(racks) == 1, len(racks))
    rack = racks[0] if racks else {}
    field_ok = (
        rack.get("classname") == "prop_dynamic_override"
        and rack.get("model") == "models/props_interiors/towel_rack.mdl"
        and norm_num(rack.get("origin", "")) == "-2501.00 -2385.00 1242.00"
        and norm_num(rack.get("angles", ""), 1) == "0.0 0.0 0.0"
        and rack.get("solid") == "6"
    )
    check("towelrack_fields", field_ok,
          {k: rack.get(k) for k in ("classname", "model", "origin", "angles", "solid")})

    final_without = [dict(e.items()) for e in final_ents if e.get("targetname") != "r145_island_c2_towelrack"]
    base_dicts = [dict(e.items()) for e in base_ents]
    check("other_entities_identical", final_without == base_dicts,
          {"final_without": len(final_without), "base": len(base_dicts)})

    vmf_text = FINAL_VMF.read_text(encoding="utf-8", errors="replace")
    check("vmf_size", FINAL_VMF.stat().st_size == 3126626, FINAL_VMF.stat().st_size)
    check("vmf_towelrack", "r145_island_c2_towelrack" in vmf_text
          and "models/props_interiors/towel_rack.mdl" in vmf_text
          and "prop_dynamic_override" in vmf_text)
    check("vmf_final_origin", "-2501.00 -2385.00 1242.00" in vmf_text)
    check("vmf_no_inside_wall_anchor", "-2517.00 -2385.00 1242.00" not in vmf_text)

    base_pack = VPK(str(BASE_VPK))
    final_pack = VPK(str(FINAL_VPK))
    names = sorted(final_pack.filenames())
    base_digests = {n: digest(base_pack[n].read()) for n in base_pack.filenames()}
    changed_entries = [n for n in names if base_digests.get(n) != digest(final_pack[n].read())]
    check("vpk_191_entries", len(names) == 191, len(names))
    check("vpk_only_c2_changed", changed_entries == ["maps/island_c2.bsp"], changed_entries)
    check("vpk_embedded_bsp_match", digest(final_pack["maps/island_c2.bsp"].read()) == digest(FINAL_BSP.read_bytes()))

    text = CONSOLE.read_text(encoding="utf-8", errors="replace")
    patterns = {
        p: text.count(p)
        for p in (
            "Map: island_c2",
            "Host_NewGame",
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
    check("console_has_map", patterns["Map: island_c2"] >= 1, patterns["Map: island_c2"])
    bad = [
        k for k in patterns
        if k not in ("Map: island_c2", "Host_NewGame", "Invalid counterterrorist spawnpoint", "No Steam logon")
        and patterns[k] != 0
    ]
    check("console_no_errors", bad == [], bad)

    box = (555, 370, 665, 455)
    before = color_counts(BEFORE_IMG, box)
    after = color_counts(AFTER_IMG, box)
    check("screenshot_sizes", Image.open(BEFORE_IMG).size == (1280, 720) and Image.open(AFTER_IMG).size == (1280, 720))
    check("towel_visible_pixel_jump",
          before["near_white"] <= 100 and after["near_white"] >= 2500 and after["mean"] >= before["mean"] + 50,
          {"before": before, "after": after})

    result = {
        "round": "R145",
        "map": "island_c2",
        "change": "出生安全屋西墙补白毛巾架（度假屋生活痕迹）",
        "entities": {"before": len(base_ents), "after": len(final_ents), "static_props": len(final.props)},
        "towelrack": {
            "targetname": "r145_island_c2_towelrack",
            "classname": "prop_dynamic_override",
            "model": "models/props_interiors/towel_rack.mdl",
            "origin": "-2501.00 -2385.00 1242.00",
            "angles": "0.0 0.0 0.0",
            "solid": "6",
            "note": "模型带 static_prop 标记，必须 prop_dynamic_override 才渲染；西墙内表面 x=-2502.26",
        },
        "failed_layouts": [
            {
                "origin": [-2517.0, -2385.0, 1242.0],
                "reason": "把 -2502.26 的西墙内表面误判成 -2518.26，毛巾架被塞进墙里，实拍完全消失；已退回 -2501.00",
            }
        ],
        "lumps": {"total": 64, "changed": changed, "only_entities": changed == [int(BSP_LUMPS.ENTITIES.value)]},
        "vpk": {
            "entries": len(names),
            "changed_vs_backup": changed_entries,
            "bytes": FINAL_VPK.stat().st_size,
            "sha256": EXPECT["final_vpk"],
        },
        "vmf": {"bytes": FINAL_VMF.stat().st_size, "entity": "r145_island_c2_towelrack"},
        "console": {"bytes": CONSOLE.stat().st_size, "patterns": patterns, "errors_other_than_known": bad},
        "visual": {
            "before_image": str(BEFORE_IMG),
            "after_image": str(AFTER_IMG),
            "roi": list(box),
            "before_near_white": before["near_white"],
            "after_near_white": after["near_white"],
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
