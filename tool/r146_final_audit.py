# -*- coding: utf-8 -*-
"""R146 最终审计：maze_c3 出生室门洞右侧施工警示桶。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw
from srctools.bsp import BSP, BSP_LUMPS
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
REPORTS = ROOT / "reports"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = MAPS / "r146_maze_c3_barrel_20261129-0328"
BASE_BSP = BACKUP / "maze_c3.bsp"
BASE_VPK = BACKUP / "maze_campaign.vpk"
FINAL_BSP = MAPS / "maze_c3.bsp"
FINAL_VMF = MAPS / "maze_c3.vmf"
FINAL_VPK = MAPS / "maze_campaign.vpk"
GAME_BSP = GAME / "maps" / "maze_c3.bsp"
GAME_VPK = GAME / "addons" / "maze_campaign.vpk"
CONSOLE = REPORTS / "r146_maze_c3_console.log"
BEFORE_IMG = REPORTS / "r146_maze_c3_before.png"
AFTER_IMG = REPORTS / "r146_maze_c3_barrel.png"
OUT = REPORTS / "r146_maze_c3_final_audit.json"

EXPECT = {
    "base_bsp": "DDAC1D377195535C3E93A040ABA1C904B5CD19A9F25D10835EF591C0546A6F37",
    "final_bsp": "6EF07E40D2B02C0A7796439F8ED97B295B9B8DE220B0FAF0CA5A3080E67EC59D",
    "base_vpk": "AE4279E16C6D01A46F49436E1ECFD0153D6B5DD14CCFDAB3AC902F59BF789C63",
    "final_vpk": "0E438C0148EABEFF55ECB21F68335BC7A02B32D271DC4EC83853D2BEFACC61D4",
}
ROI = (960, 150, 1180, 500)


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
    """统计警示桶 ROI 的橙色、近白像素与平均亮度。"""
    img = Image.open(path).convert("RGB").crop(box)
    px = list(img.getdata())
    orange = sum(1 for r, g, b in px if r >= 185 and 60 <= g <= 175 and b <= 95)
    white = sum(1 for r, g, b in px if r >= 175 and g >= 165 and b >= 155)
    bright = sum(1 for r, g, b in px if (r + g + b) / 3 >= 110)
    return {
        "box": list(box),
        "total": len(px),
        "orange": orange,
        "near_white": white,
        "bright": bright,
        "orange_ratio": round(orange / len(px), 4),
        "mean": round(sum(r + g + b for r, g, b in px) / (3 * len(px)), 2),
    }


def make_compare() -> None:
    """生成前后 ROI 并排对照和 3 倍细节裁切。"""
    before = Image.open(BEFORE_IMG).convert("RGB").crop(ROI).resize((440, 700))
    after = Image.open(AFTER_IMG).convert("RGB").crop(ROI).resize((440, 700))
    canvas = Image.new("RGB", (900, 760), (24, 24, 24))
    canvas.paste(before, (0, 40))
    canvas.paste(after, (460, 40))
    draw = ImageDraw.Draw(canvas)
    draw.text((10, 12), "BEFORE  R144 final (right side empty)", fill=(220, 220, 220))
    draw.text((470, 12), "AFTER   R146 traffic barrel", fill=(255, 190, 80))
    canvas.save(REPORTS / "r146_maze_c3_compare.png")
    img = Image.open(AFTER_IMG).convert("RGB").crop((960, 150, 1180, 500))
    img.resize((660, 1050)).save(REPORTS / "r146_maze_c3_barrel_crop.png")


def main() -> None:
    """执行审计并写 JSON。"""
    make_compare()
    checks: list[dict[str, object]] = []

    def check(name: str, ok: bool, detail: object = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    for key, path, size in [
        ("base_bsp", BASE_BSP, 14573046),
        ("final_bsp", FINAL_BSP, 14648874),
        ("base_vpk", BASE_VPK, 78611656),
        ("final_vpk", FINAL_VPK, 78687484),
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

    barrels = [e for e in final_ents if e.get("targetname") == "r146_maze_c3_barrel"]
    check("barrel_count_1", len(barrels) == 1, len(barrels))
    barrel = barrels[0] if barrels else {}
    field_ok = (
        barrel.get("classname") == "prop_dynamic_override"
        and barrel.get("model") == "models/props_fairgrounds/traffic_barrel.mdl"
        and norm_num(barrel.get("origin", "")) == "2012.00 -100.00 33.50"
        and norm_num(barrel.get("angles", ""), 1) == "0.0 0.0 0.0"
        and barrel.get("solid") == "6"
    )
    check("barrel_fields", field_ok,
          {k: barrel.get(k) for k in ("classname", "model", "origin", "angles", "solid")})

    final_without = [dict(e.items()) for e in final_ents if e.get("targetname") != "r146_maze_c3_barrel"]
    base_dicts = [dict(e.items()) for e in base_ents]
    check("other_entities_identical", final_without == base_dicts,
          {"final_without": len(final_without), "base": len(base_dicts)})

    vmf_text = FINAL_VMF.read_text(encoding="utf-8", errors="replace")
    check("vmf_size", FINAL_VMF.stat().st_size == 3473649, FINAL_VMF.stat().st_size)
    check("vmf_barrel", "r146_maze_c3_barrel" in vmf_text
          and "models/props_fairgrounds/traffic_barrel.mdl" in vmf_text
          and "prop_dynamic_override" in vmf_text)
    check("vmf_final_origin", "2012.00 -100.00 33.50" in vmf_text)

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
    check("console_has_host_newgame", patterns["Host_NewGame"] >= 1, patterns["Host_NewGame"])
    bad = [
        k for k in patterns
        if k not in ("Map: maze_c3", "Host_NewGame", "Invalid counterterrorist spawnpoint", "No Steam logon")
        and patterns[k] != 0
    ]
    check("console_no_errors", bad == [], bad)

    before = color_counts(BEFORE_IMG, ROI)
    after = color_counts(AFTER_IMG, ROI)
    check("screenshot_sizes", Image.open(BEFORE_IMG).size == (1280, 720) and Image.open(AFTER_IMG).size == (1280, 720))
    check("barrel_visible_pixel_jump",
          before["orange"] <= 200 and after["orange"] >= 1200 and after["mean"] >= before["mean"] + 30,
          {"before": before, "after": after})

    result = {
        "round": "R146",
        "map": "maze_c3",
        "change": "出生室门洞右侧、走廊口前补施工警示桶（橙色高对比工业细节）",
        "entities": {"before": len(base_ents), "after": len(final_ents), "static_props": len(final.props)},
        "barrel": {
            "targetname": "r146_maze_c3_barrel",
            "classname": "prop_dynamic_override",
            "model": "models/props_fairgrounds/traffic_barrel.mdl",
            "origin": "2012.00 -100.00 33.50",
            "angles": "0.0 0.0 0.0",
            "solid": "6",
            "note": "最初放在 y=-25 时开局直接 Host_Changelevel 到 credits；y=-100 实拍稳定通过，保留碰撞",
        },
        "failed_layouts": [
            {
                "origin": [2012.0, -25.0, 33.5],
                "reason": "solid 6 放在北墙根 y=-25 时，开局约 1 秒内 Host_Changelevel -> credits；同点 solid 0 不复现，说明是碰撞体与门口既有触发放大器的空间冲突",
            }
        ],
        "lumps": {"total": 64, "changed": changed, "only_entities": changed == [int(BSP_LUMPS.ENTITIES.value)]},
        "vpk": {
            "entries": len(names),
            "changed_vs_backup": changed_entries,
            "bytes": FINAL_VPK.stat().st_size,
            "sha256": EXPECT["final_vpk"],
        },
        "vmf": {"bytes": FINAL_VMF.stat().st_size, "entity": "r146_maze_c3_barrel"},
        "console": {"bytes": CONSOLE.stat().st_size, "patterns": patterns, "errors_other_than_known": bad},
        "visual": {
            "before_image": str(BEFORE_IMG),
            "after_image": str(AFTER_IMG),
            "roi": list(ROI),
            "before_orange": before["orange"],
            "after_orange": after["orange"],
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
