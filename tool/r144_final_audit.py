# -*- coding: utf-8 -*-
"""R144 最终审计：maze_c3 出生室消防立管。

检查：
1. 64 个 BSP lump 只允许 ENTITIES 变化；
2. 实体 525→526、static props 243 不变，新增实体字段正确；
3. VMF 同步实体、无前两版失败候选残留；
4. VPK 191 条只变 maps/maze_c3.bsp，游戏副本同哈希；
5. console 无材质/模型/MapEntity/Engine Error/Leak；
6. 截图消防立管区域红色像素从 0 跳到可见值。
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
BACKUP = MAPS / "r144_maze_c3_gasmeter_20261129-0240"
BASE_BSP = BACKUP / "maze_c3.bsp"
BASE_VPK = BACKUP / "maze_campaign.vpk"
FINAL_BSP = MAPS / "maze_c3.bsp"
FINAL_VMF = MAPS / "maze_c3.vmf"
FINAL_VPK = MAPS / "maze_campaign.vpk"
GAME_BSP = GAME / "maps" / "maze_c3.bsp"
GAME_VPK = GAME / "addons" / "maze_campaign.vpk"
CONSOLE = REPORTS / "r144_maze_c3_console.log"
BEFORE_IMG = REPORTS / "r144_maze_c3_before.png"
AFTER_IMG = REPORTS / "r144_maze_c3_firepipe.png"
OUT = REPORTS / "r144_maze_c3_final_audit.json"

EXPECT = {
    "base_bsp": "3A43F5F1760F708DFB75A1035E4EEA8A0EA5160795E53BA65DEAB666DED08306",
    "final_bsp": "DDAC1D377195535C3E93A040ABA1C904B5CD19A9F25D10835EF591C0546A6F37",
    "base_vpk": "628C4570D75347190BAC33606373B5222B0B3214F7F16BC217ED50040BE1C409",
    "final_vpk": "AE4279E16C6D01A46F49436E1ECFD0153D6B5DD14CCFDAB3AC902F59BF789C63",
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
    """统计消防立管区域的红色与近白像素。"""
    img = Image.open(path).convert("RGB").crop(box)
    px = list(img.getdata())
    red = sum(1 for r, g, b in px if r >= 80 and r >= g * 1.35 and r >= b * 1.15)
    white = sum(1 for r, g, b in px if r >= 170 and g >= 165 and b >= 155)
    return {
        "box": list(box),
        "total": len(px),
        "red": red,
        "near_white": white,
        "red_ratio": round(red / len(px), 4),
        "white_ratio": round(white / len(px), 4),
    }


def main() -> None:
    """执行审计并写 JSON。"""
    checks: list[dict[str, object]] = []

    def check(name: str, ok: bool, detail: object = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    for key, path, size in [
        ("base_bsp", BASE_BSP, 14497582),
        ("final_bsp", FINAL_BSP, 14573046),
        ("base_vpk", BASE_VPK, 78536192),
        ("final_vpk", FINAL_VPK, 78611656),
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
    check(
        "other_63_lumps_byte_same",
        all(
            base_lumps[i].data == final_lumps[i].data
            for i in range(64)
            if i != int(BSP_LUMPS.ENTITIES.value)
        ),
    )

    base_ents = base.ents.entities
    final_ents = final.ents.entities
    check("entity_count_plus_one", len(final_ents) == len(base_ents) + 1,
          {"before": len(base_ents), "after": len(final_ents)})
    check("static_props_unchanged", len(final.props) == len(base.props) == 243,
          {"before": len(base.props), "after": len(final.props)})

    pipes = [e for e in final_ents if e.get("targetname") == "r144_maze_c3_firepipe"]
    check("firepipe_count_1", len(pipes) == 1, len(pipes))
    pipe = pipes[0] if pipes else {}
    field_ok = (
        pipe.get("classname") == "prop_dynamic_override"
        and pipe.get("model") == "models/props_equipment/firepipe01.mdl"
        and norm_num(pipe.get("origin", "")) == "1840.00 -5.00 32.00"
        and norm_num(pipe.get("angles", ""), 1) == "0.0 180.0 0.0"
        and pipe.get("solid") == "6"
    )
    check("firepipe_fields", field_ok,
          {k: pipe.get(k) for k in ("classname", "model", "origin", "angles", "solid")})

    final_without = [dict(e.items()) for e in final_ents if e.get("targetname") != "r144_maze_c3_firepipe"]
    base_dicts = [dict(e.items()) for e in base_ents]
    check("other_entities_identical", final_without == base_dicts,
          {"final_without": len(final_without), "base": len(base_dicts)})

    vmf_text = FINAL_VMF.read_text(encoding="utf-8", errors="replace")
    check("vmf_size", FINAL_VMF.stat().st_size == 3473244, FINAL_VMF.stat().st_size)
    check("vmf_firepipe", "r144_maze_c3_firepipe" in vmf_text
          and "models/props_equipment/firepipe01.mdl" in vmf_text
          and "prop_dynamic_override" in vmf_text)
    check("vmf_no_failed_candidates", all(
        token not in vmf_text
        for token in ("r144_maze_c3_gasmeter", "r144_maze_c3_meterbox")
    ))

    base_pack = VPK(str(BASE_VPK))
    final_pack = VPK(str(FINAL_VPK))
    names = sorted(final_pack.filenames())
    base_digests = {n: digest(base_pack[n].read()) for n in base_pack.filenames()}
    changed_entries = [n for n in names if base_digests.get(n) != digest(final_pack[n].read())]
    check("vpk_191_entries", len(names) == 191, len(names))
    check("vpk_only_c3_changed", changed_entries == ["maps/maze_c3.bsp"], changed_entries)
    check("vpk_embedded_bsp_match", digest(final_pack["maps/maze_c3.bsp"].read()) == digest(FINAL_BSP.read_bytes()))

    text = CONSOLE.read_text(encoding="utf-8", errors="replace")
    patterns = {
        p: text.count(p)
        for p in (
            "Map: maze_c3",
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
    check("console_has_map", patterns["Map: maze_c3"] >= 1, patterns["Map: maze_c3"])
    bad = [
        k for k in patterns
        if k not in ("Map: maze_c3", "Host_NewGame", "Invalid counterterrorist spawnpoint", "No Steam logon")
        and patterns[k] != 0
    ]
    check("console_no_errors", bad == [], bad)

    box = (400, 120, 500, 390)
    before = color_counts(BEFORE_IMG, box)
    after = color_counts(AFTER_IMG, box)
    check("screenshot_sizes", Image.open(BEFORE_IMG).size == (1280, 720) and Image.open(AFTER_IMG).size == (1280, 720))
    check("firepipe_visible_pixel_jump",
          before["red"] == 0 and after["red"] >= 2000 and after["near_white"] >= 150,
          {"before": before, "after": after})

    result = {
        "round": "R144",
        "map": "maze_c3",
        "change": "出生室北墙左侧、门洞旁补旧消防立管（红色竖管+阀门+白管）",
        "entities": {"before": len(base_ents), "after": len(final_ents), "static_props": len(final.props)},
        "firepipe": {
            "targetname": "r144_maze_c3_firepipe",
            "classname": "prop_dynamic_override",
            "model": "models/props_equipment/firepipe01.mdl",
            "origin": "1840.00 -5.00 32.00",
            "angles": "0.0 180.0 0.0",
            "solid": "6",
            "note": "模型带 static_prop 标记，必须 prop_dynamic_override 才渲染",
        },
        "failed_candidates": [
            {"model": "models/props_urban/gas_meter.mdl", "reason": "实拍像墙上的白色马桶，不合格"},
            {"model": "models/props_fairgrounds/fairgrounds_electric_box001.mdl", "reason": "实拍像白色货架，不合格"},
        ],
        "lumps": {"total": 64, "changed": changed, "only_entities": changed == [int(BSP_LUMPS.ENTITIES.value)]},
        "vpk": {
            "entries": len(names),
            "changed_vs_backup": changed_entries,
            "bytes": FINAL_VPK.stat().st_size,
            "sha256": EXPECT["final_vpk"],
        },
        "vmf": {"bytes": FINAL_VMF.stat().st_size, "entity": "r144_maze_c3_firepipe"},
        "console": {"bytes": CONSOLE.stat().st_size, "patterns": patterns, "errors_other_than_known": bad},
        "visual": {
            "before_image": str(BEFORE_IMG),
            "after_image": str(AFTER_IMG),
            "roi": list(box),
            "before_red": before["red"],
            "after_red": after["red"],
            "before_near_white": before["near_white"],
            "after_near_white": after["near_white"],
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
