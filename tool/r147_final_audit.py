# -*- coding: utf-8 -*-
"""R147 最终审计：island_c2 出生安全屋西墙救生圈。

检查：
1. 64 个 BSP lump 只允许 ENTITIES 变化；
2. 实体数 +1，static props 不变，新增实体字段正确；
3. VMF 同步实体；
4. VPK 191 条只变 maps/island_c2.bsp，游戏副本同哈希；
5. console 无材质/模型/MapEntity/Engine Error/Leak；
6. 截图救生圈区域红/白像素明显跃升。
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
BACKUP = MAPS / "r147_island_c2_lifering_20261129-0356"
BASE_BSP = BACKUP / "island_c2.bsp"
BASE_VPK = BACKUP / "island_campaign.vpk"
FINAL_BSP = MAPS / "campaign" / "island_c2.bsp"
FINAL_VMF = MAPS / "campaign" / "island_c2.vmf"
FINAL_VPK = MAPS / "island_campaign.vpk"
GAME_BSP = GAME / "maps" / "island_c2.bsp"
GAME_VPK = GAME / "addons" / "island_campaign.vpk"
CONSOLE = REPORTS / "r147_island_c2_console.log"
BEFORE_IMG = REPORTS / "r147_island_c2_before.png"
AFTER_IMG = REPORTS / "r147_island_c2_lifering.png"
OUT = REPORTS / "r147_island_c2_final_audit.json"

EXPECT = {
    "base_bsp": "D655CE0A08648B7A2AB9EC19CB20427AEA8750CD0E548E8358F36665BDD4443F",
    "final_bsp": "D0A2983CD5243A409F53D1E0493C4E37EA4B24BFFF986C721273764BAEEDBB5C",
    "base_vpk": "8F95580565488BB116A2A3572BB92982658F95C10425568170596970ED92E82B",
    "final_vpk": "E77A16BED5AAF1C660721F2AFF39C3AC9491EA3A6AEF245A9599EDEF04DE2590",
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
    """统计救生圈区域的红色、白色与平均亮度。"""
    img = Image.open(path).convert("RGB").crop(box)
    px = list(img.getdata())
    red = sum(1 for r, g, b in px if r >= 150 and r >= g * 1.5 and r >= b * 1.5)
    white = sum(1 for r, g, b in px if r >= 180 and g >= 175 and b >= 165)
    bright = sum(1 for r, g, b in px if (r + g + b) / 3 >= 110)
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
        ("base_bsp", BASE_BSP, 11869196),
        ("final_bsp", FINAL_BSP, 12001624),
        ("base_vpk", BASE_VPK, 103671877),
        ("final_vpk", FINAL_VPK, 103804305),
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

    rings = [e for e in final_ents if e.get("targetname") == "r147_island_c2_lifering"]
    check("lifering_count_1", len(rings) == 1, len(rings))
    ring = rings[0] if rings else {}
    field_ok = (
        ring.get("classname") == "prop_dynamic_override"
        and ring.get("model") == "models/props_urban/life_ring001.mdl"
        and norm_num(ring.get("origin", "")) == "-2500.50 -2385.00 1320.00"
        and norm_num(ring.get("angles", ""), 1) == "90.0 0.0 0.0"
        and ring.get("solid") == "6"
    )
    check("lifering_fields", field_ok,
          {k: ring.get(k) for k in ("classname", "model", "origin", "angles", "solid")})

    final_without = [dict(e.items()) for e in final_ents if e.get("targetname") != "r147_island_c2_lifering"]
    base_dicts = [dict(e.items()) for e in base_ents]
    check("other_entities_identical", final_without == base_dicts,
          {"final_without": len(final_without), "base": len(base_dicts)})

    vmf_text = FINAL_VMF.read_text(encoding="utf-8", errors="replace")
    check("vmf_size", FINAL_VMF.stat().st_size == 3127032, FINAL_VMF.stat().st_size)
    check("vmf_lifering", "r147_island_c2_lifering" in vmf_text
          and "models/props_urban/life_ring001.mdl" in vmf_text
          and "prop_dynamic_override" in vmf_text)
    check("vmf_final_origin", "-2500.50 -2385.00 1320.00" in vmf_text)
    check("vmf_no_trial_anchor", "-2500.50 -2325.00 1258.00" not in vmf_text)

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

    box = (560, 235, 690, 325)
    before = color_counts(BEFORE_IMG, box)
    after = color_counts(AFTER_IMG, box)
    check("screenshot_sizes", Image.open(BEFORE_IMG).size == (1280, 720) and Image.open(AFTER_IMG).size == (1280, 720))
    check("lifering_visible_pixel_jump",
          before["red"] == 0 and before["near_white"] == 0
          and after["red"] >= 300 and after["near_white"] >= 1000
          and after["mean"] >= before["mean"] + 40,
          {"before": before, "after": after})

    result = {
        "round": "R147",
        "map": "island_c2",
        "change": "出生安全屋西墙、白毛巾架正上方补红白救生圈（海岛度假屋水上安全锚点）",
        "entities": {"before": len(base_ents), "after": len(final_ents), "static_props": len(final.props)},
        "lifering": {
            "targetname": "r147_island_c2_lifering",
            "classname": "prop_dynamic_override",
            "model": "models/props_urban/life_ring001.mdl",
            "origin": "-2500.50 -2385.00 1320.00",
            "angles": "90.0 0.0 0.0",
            "solid": "6",
            "note": "模型默认平躺，pitch 90 转成竖挂；西墙内表面 x=-2502.26；落在 R145 毛巾架正上方避开角色遮挡",
        },
        "failed_layouts": [
            {
                "origin": [-2500.5, -2325.0, 1258.0],
                "reason": "落在毛巾架右侧，实拍被 Coach 与手枪挡住，救生圈不可见；已上移到毛巾架正上方同一墙面",
            }
        ],
        "lumps": {"total": 64, "changed": changed, "only_entities": changed == [int(BSP_LUMPS.ENTITIES.value)]},
        "vpk": {
            "entries": len(names),
            "changed_vs_backup": changed_entries,
            "bytes": FINAL_VPK.stat().st_size,
            "sha256": EXPECT["final_vpk"],
        },
        "vmf": {"bytes": FINAL_VMF.stat().st_size, "entity": "r147_island_c2_lifering"},
        "console": {"bytes": CONSOLE.stat().st_size, "patterns": patterns, "errors_other_than_known": bad},
        "visual": {
            "before_image": str(BEFORE_IMG),
            "after_image": str(AFTER_IMG),
            "roi": list(box),
            "before_red": before["red"],
            "after_red": after["red"],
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
