# -*- coding: utf-8 -*-
"""R143 最终审计：maze_c2 出生室消防水带箱。

检查项：
1. 项目根 BSP 从旧版纠正到游戏实际版本，再注入；
2. 64 个 BSP lump 只允许 ENTITIES 变化，其余 63 个载荷逐字节一致；
3. 实体 632→633、静态道具 243 不变，新增实体字段正确；
4. VPK 191 条只变 maps/maze_c2.bsp，游戏副本哈希一致；
5. 最终 console 无材质/模型/MapEntity/Engine Error/Leak；
6. 截图牌面区域红色/玻璃像素从 0 跳到可见值。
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

BACKUP = MAPS / "r143_maze_c2_hose_20261129-0205"
BASE_BSP = BACKUP / "canonical_maze_c2.bsp"
BASE_VPK = BACKUP / "maze_campaign.vpk"
STALE_BSP = BACKUP / "maze_c2.bsp"
FINAL_BSP = MAPS / "maze_c2.bsp"
FINAL_VMF = MAPS / "maze_c2.vmf"
FINAL_VPK = MAPS / "maze_campaign.vpk"
GAME_BSP = GAME / "maps" / "maze_c2.bsp"
GAME_VPK = GAME / "addons" / "maze_campaign.vpk"
CONSOLE = REPORTS / "r143_maze_c2_console.log"
BEFORE_IMG = REPORTS / "r143_maze_c2_before.png"
AFTER_IMG = REPORTS / "r143_maze_c2_after.png"
OUT = REPORTS / "r143_maze_c2_final_audit.json"

EXPECT = {
    "canonical_bsp": "DD7B9B4236EA8A6F59E7DFFC9DE92628FF3C9D5063E4A517EEE28C88EF8D533C",
    "stale_bsp": "A5AF9CFA12CE91575FBA98F19E6CC271CBFEEAAEE7B8EF426519ABDCADA883FD",
    "final_bsp": "FE77B97E55F9D7DA3ED33640F63E46B5B4FFC21C23F8339B9C66380BDF93B693",
    "base_vpk": "06D66DCF16AB0FCFE3CC3EF4E7FC45320487013F1320B460D0918CBF474B8FBF",
    "final_vpk": "628C4570D75347190BAC33606373B5222B0B3214F7F16BC217ED50040BE1C409",
}


def sha(path: Path) -> str:
    """文件 SHA256（大写）。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容短摘要，用于 VPK 条目对比。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def norm_num(value: str, digits: int = 2) -> str:
    """归一 origin/angles 数字。"""
    return " ".join(f"{float(x):.{digits}f}" for x in value.split())


def color_counts(path: Path, box: tuple[int, int, int, int]) -> dict[str, object]:
    """统计消防箱区域的红色与近白像素。"""
    img = Image.open(path).convert("RGB").crop(box)
    px = list(img.getdata())
    red = sum(1 for r, g, b in px if r >= 75 and r >= g * 1.35 and r >= b * 1.20)
    white = sum(1 for r, g, b in px if r >= 170 and g >= 165 and b >= 150)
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
        ("canonical_bsp", BASE_BSP, 14151832),
        ("stale_bsp", STALE_BSP, 16853460),
        ("final_bsp", FINAL_BSP, 14253916),
        ("base_vpk", BASE_VPK, 78434108),
        ("final_vpk", FINAL_VPK, 78536192),
    ]:
        actual = sha(path)
        check(f"{key}_exists", path.exists())
        check(f"{key}_size", path.stat().st_size == size, path.stat().st_size)
        check(f"{key}_sha", actual == EXPECT[key], actual)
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

    hoses = [e for e in final_ents if e.get("targetname") == "r143_maze_c2_hosebox"]
    check("hosebox_count_1", len(hoses) == 1, len(hoses))
    hose = hoses[0] if hoses else {}
    field_ok = (
        hose.get("classname") == "prop_dynamic_override"
        and hose.get("model") == "models/props_equipment/firehosebox01.mdl"
        and norm_num(hose.get("origin", "")) == "2004.00 -6.10 100.00"
        and norm_num(hose.get("angles", ""), 1) == "0.0 270.0 0.0"
        and hose.get("solid") == "6"
    )
    check("hosebox_fields", field_ok,
          {k: hose.get(k) for k in ("classname", "model", "origin", "angles", "solid")})

    final_without = [dict(e.items()) for e in final_ents if e.get("targetname") != "r143_maze_c2_hosebox"]
    base_dicts = [dict(e.items()) for e in base_ents]
    check("other_entities_identical", final_without == base_dicts,
          {"final_without": len(final_without), "base": len(base_dicts)})

    vmf_text = FINAL_VMF.read_text(encoding="utf-8", errors="replace")
    check("vmf_size", FINAL_VMF.stat().st_size == 1738095, FINAL_VMF.stat().st_size)
    check("vmf_hosebox", "r143_maze_c2_hosebox" in vmf_text
          and "models/props_equipment/firehosebox01.mdl" in vmf_text
          and "prop_dynamic_override" in vmf_text)
    check("vmf_no_stale_rain", all(token not in vmf_text for token in
          ("env_screenoverlay", "rain_screen", "Soundscape.MazeRain")))

    base_pack = VPK(str(BASE_VPK))
    final_pack = VPK(str(FINAL_VPK))
    names = sorted(final_pack.filenames())
    base_digests = {n: digest(base_pack[n].read()) for n in base_pack.filenames()}
    changed_entries = [n for n in names if base_digests.get(n) != digest(final_pack[n].read())]
    check("vpk_191_entries", len(names) == 191, len(names))
    check("vpk_only_c2_changed", changed_entries == ["maps/maze_c2.bsp"], changed_entries)
    check("vpk_embedded_bsp_match", digest(final_pack["maps/maze_c2.bsp"].read()) == digest(FINAL_BSP.read_bytes()))
    check("vpk_c2_baseline_was_canonical",
          digest(base_pack["maps/maze_c2.bsp"].read()) == "DD7B9B4236EA8A6F",
          digest(base_pack["maps/maze_c2.bsp"].read()))

    text = CONSOLE.read_text(encoding="utf-8", errors="replace")
    patterns = {
        p: text.count(p)
        for p in (
            "Map: maze_c2",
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
    check("console_has_map", patterns["Map: maze_c2"] >= 1, patterns["Map: maze_c2"])
    bad = [
        k for k in patterns
        if k not in ("Map: maze_c2", "Host_NewGame", "Invalid counterterrorist spawnpoint", "No Steam logon")
        and patterns[k] != 0
    ]
    check("console_no_errors", bad == [], bad)

    box = (790, 245, 920, 370)
    before = color_counts(BEFORE_IMG, box)
    after = color_counts(AFTER_IMG, box)
    check("screenshot_sizes", Image.open(BEFORE_IMG).size == (1280, 720) and Image.open(AFTER_IMG).size == (1280, 720))
    check("hosebox_visible_pixel_jump",
          before["red"] == 0 and after["red"] >= 250 and after["near_white"] >= 800,
          {"before": before, "after": after})

    result = {
        "round": "R143",
        "map": "maze_c2",
        "change": "出生室北墙右侧、门洞旁补旧消防水带箱（红立管+玻璃箱+水带+灭火器）",
        "canonicalization": {
            "issue": "项目根 maps/maze_c2.bsp 为 16,853,460 B / A5AF9C... 旧版，游戏实际读 14,151,832 B / DD7B9B... 版本",
            "stale_root": {"bytes": 16853460, "sha256": EXPECT["stale_bsp"]},
            "canonical": {"bytes": 14151832, "sha256": EXPECT["canonical_bsp"]},
            "action": "先把旧根替换为战役包/游戏副本同版 BSP，再注入实体",
        },
        "entities": {"before": len(base_ents), "after": len(final_ents), "static_props": len(final.props)},
        "vmf": {
            "bytes": FINAL_VMF.stat().st_size,
            "entity": "r143_maze_c2_hosebox",
            "stale_rain_tokens": [t for t in ("env_screenoverlay", "rain_screen", "Soundscape.MazeRain") if t in vmf_text],
        },
        "hosebox": {
            "targetname": "r143_maze_c2_hosebox",
            "classname": "prop_dynamic_override",
            "model": "models/props_equipment/firehosebox01.mdl",
            "origin": "2004.00 -6.10 100.00",
            "angles": "0.0 270.0 0.0",
            "solid": "6",
            "note": "模型 MDL 带 static_prop 标记，必须用 prop_dynamic_override 才能渲染",
        },
        "lumps": {"total": 64, "changed": changed, "only_entities": changed == [int(BSP_LUMPS.ENTITIES.value)]},
        "vpk": {
            "entries": len(names),
            "changed_vs_backup": changed_entries,
            "bytes": FINAL_VPK.stat().st_size,
            "sha256": EXPECT["final_vpk"],
        },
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
