# -*- coding: utf-8 -*-
"""R149 最终审计：wheat_c3 军用卡车东侧绿色拖拉机。

检查：
1. 64 个 BSP lump 只允许 ENTITIES 变化；
2. 实体数 +1，static props 不变，新增实体字段正确；
3. VMF 同步实体，且没有旧试错坐标；
4. VPK 202 条只变 maps/wheat_c3.bsp，游戏副本同哈希；
5. console 无材质/模型/MapEntity/Engine Error/Leak，且无 Host_Changelevel；
6. 截图右侧拖拉机 ROI 绿色像素明显跃升。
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
BACKUP = MAPS / "r149_wheat_c3_tractor_20261129-0427"
BASE_BSP = BACKUP / "wheat_c3.bsp"
BASE_VPK = BACKUP / "wheat_campaign.vpk"
FINAL_BSP = MAPS / "campaign" / "wheat_c3.bsp"
FINAL_VMF = MAPS / "campaign" / "wheat_c3.vmf"
FINAL_VPK = MAPS / "wheat_campaign.vpk"
GAME_BSP = GAME / "maps" / "wheat_c3.bsp"
GAME_VPK = GAME / "addons" / "wheat_campaign.vpk"
CONSOLE = REPORTS / "r149_wheat_c3_console.log"
BEFORE_IMG = REPORTS / "r136_wheat_c3_radio_default.png"
AFTER_IMG = REPORTS / "r149_wheat_c3_tractor_final.png"
OUT = REPORTS / "r149_wheat_c3_final_audit.json"

EXPECT = {
    "base_bsp": "7B51C6B7D18BC67B9845AA50F9F9AC7A457BC0CFB3F7CE78D78D742AE2B46698",
    "final_bsp": "D134856A2560CC327F5701F651FEE0F43AA22A40E8BD12F08DE6DB477F2BE385",
    "base_vpk": "F2BF8D9108F78959FBFE1538A34AF777BCEC34F8F9BB8F196082DF5D2EFAC5A8",
    "final_vpk": "B957D3F233B41A9EFF0C7A5905BA4D40404FCA8ED74286BE113F58CE3D1AB4F0",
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


def roi_counts(path: Path, box: tuple[int, int, int, int]) -> dict[str, object]:
    """统计拖拉机 ROI 的绿色、亮像素与平均亮度。"""
    img = Image.open(path).convert("RGB").crop(box)
    px = list(img.getdata())
    green = sum(1 for r, g, b in px if g >= 70 and g >= r + 12 and g >= b + 8)
    bright = sum(1 for r, g, b in px if (r + g + b) / 3 >= 110)
    dark = sum(1 for r, g, b in px if (r + g + b) / 3 < 45)
    return {
        "box": list(box),
        "total": len(px),
        "green": green,
        "bright": bright,
        "dark": dark,
        "mean": round(sum(r + g + b for r, g, b in px) / (3 * len(px)), 2),
    }


def main() -> None:
    """执行审计并写 JSON。"""
    checks: list[dict[str, object]] = []

    def check(name: str, ok: bool, detail: object = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    for key, path, size in [
        ("base_bsp", BASE_BSP, 15246276),
        ("final_bsp", FINAL_BSP, 15246636),
        ("base_vpk", BASE_VPK, 111626300),
        ("final_vpk", FINAL_VPK, 111626660),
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

    tractors = [e for e in final_ents if e.get("targetname") == "r149_wheat_c3_tractor"]
    check("tractor_count_1", len(tractors) == 1, len(tractors))
    tractor = tractors[0] if tractors else {}
    field_ok = (
        tractor.get("classname") == "prop_dynamic_override"
        and tractor.get("model") == "models/props_vehicles/tractor01.mdl"
        and norm_num(tractor.get("origin", "")) == "3485.00 1420.00 523.70"
        and norm_num(tractor.get("angles", ""), 1) == "0.0 180.0 0.0"
        and tractor.get("solid") == "6"
        and tractor.get("skin") == "0"
    )
    check("tractor_fields", field_ok,
          {k: tractor.get(k) for k in ("classname", "model", "origin", "angles", "solid", "skin")})

    final_without = [dict(e.items()) for e in final_ents if e.get("targetname") != "r149_wheat_c3_tractor"]
    base_dicts = [dict(e.items()) for e in base_ents]
    check("other_entities_identical", final_without == base_dicts,
          {"final_without": len(final_without), "base": len(base_dicts)})

    vmf_text = FINAL_VMF.read_text(encoding="utf-8", errors="replace")
    check("vmf_size", FINAL_VMF.stat().st_size == 2653059, FINAL_VMF.stat().st_size)
    check("vmf_tractor", "r149_wheat_c3_tractor" in vmf_text
          and "models/props_vehicles/tractor01.mdl" in vmf_text
          and "prop_dynamic_override" in vmf_text)
    check("vmf_final_origin", "3485.00 1420.00 523.70" in vmf_text)
    check("vmf_no_trial_anchor", "3560.00 1420.00 523.70" not in vmf_text)

    base_pack = VPK(str(BASE_VPK))
    final_pack = VPK(str(FINAL_VPK))
    names = sorted(final_pack.filenames())
    base_digests = {n: digest(base_pack[n].read()) for n in base_pack.filenames()}
    changed_entries = [n for n in names if base_digests.get(n) != digest(final_pack[n].read())]
    check("vpk_202_entries", len(names) == 202, len(names))
    check("vpk_only_wheat_c3_changed", changed_entries == ["maps/wheat_c3.bsp"], changed_entries)
    check("vpk_embedded_bsp_match", digest(final_pack["maps/wheat_c3.bsp"].read()) == digest(FINAL_BSP.read_bytes()))

    text = CONSOLE.read_text(encoding="utf-8", errors="replace")
    patterns = {
        p: text.count(p)
        for p in (
            "Map: wheat_c3",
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
    check("console_has_map", patterns["Map: wheat_c3"] >= 1, patterns["Map: wheat_c3"])
    check("console_no_changelevel", patterns["Host_Changelevel"] == 0, patterns["Host_Changelevel"])
    bad = [
        k for k in patterns
        if k not in ("Map: wheat_c3", "Host_NewGame", "Host_Changelevel", "Invalid counterterrorist spawnpoint", "No Steam logon")
        and patterns[k] != 0
    ]
    check("console_no_errors", bad == [], bad)

    box = (930, 80, 1270, 360)
    before = roi_counts(BEFORE_IMG, box)
    after = roi_counts(AFTER_IMG, box)
    check("screenshot_sizes", Image.open(BEFORE_IMG).size == (1280, 720) and Image.open(AFTER_IMG).size == (1280, 720))
    check("tractor_green_pixel_jump",
          before["green"] <= 1600 and after["green"] >= 6000 and after["green"] >= before["green"] + 5000,
          {"before": before, "after": after})

    result = {
        "round": "R149",
        "map": "wheat_c3",
        "change": "军用卡车东侧补绿色拖拉机（农场车辆组合）",
        "entities": {"before": len(base_ents), "after": len(final_ents), "static_props": len(final.props)},
        "tractor": {
            "targetname": "r149_wheat_c3_tractor",
            "classname": "prop_dynamic_override",
            "model": "models/props_vehicles/tractor01.mdl",
            "origin": "3485.00 1420.00 523.70",
            "angles": "0.0 180.0 0.0",
            "solid": "6",
            "skin": "0",
            "hull": "(-191.26,-88.02,-4.66)..(129.61,88.02,181.63)",
            "note": "绿色拖拉机+橙色三角警示牌；x=3560 被右缘切半，x=3485 整车进画；与卡车 x 间隙约 35",
        },
        "failed_layouts": [
            {
                "origin": [3560.0, 1420.0, 523.7],
                "reason": "拖拉机右半车身被 1280 画面右缘切掉；未采用",
            },
        ],
        "lumps": {"total": 64, "changed": changed, "only_entities": changed == [int(BSP_LUMPS.ENTITIES.value)]},
        "vpk": {
            "entries": len(names),
            "changed_vs_backup": changed_entries,
            "bytes": FINAL_VPK.stat().st_size,
            "sha256": EXPECT["final_vpk"],
        },
        "vmf": {"bytes": FINAL_VMF.stat().st_size, "entity": "r149_wheat_c3_tractor"},
        "console": {"bytes": CONSOLE.stat().st_size, "patterns": patterns, "errors_other_than_known": bad},
        "visual": {
            "before_image": str(BEFORE_IMG),
            "after_image": str(AFTER_IMG),
            "roi": list(box),
            "before_green": before["green"],
            "after_green": after["green"],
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
