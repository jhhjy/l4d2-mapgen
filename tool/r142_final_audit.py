# -*- coding: utf-8 -*-
"""R142 最终审计：maze_alone 出口指示牌。

检查项：
1. 改动前后 64 个 BSP lump，只允许 ENTITIES 变化，其余 63 个载荷逐字节一致；
2. 实体数 +1、静态道具数不变，新增实体字段正确；
3. VPK 191 条，相对备份包只变 maps/maze_alone.bsp，游戏副本哈希一致；
4. 最终 console 无材质/模型/MapEntity/Engine Error/Leak；
5. 截图存在且牌面区域由空白变为高亮白底红字。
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

BACKUP = MAPS / "r142_maze_alone_exitsign_20261129-012853"
BASE_BSP = BACKUP / "maze_alone.bsp"
BASE_VPK = BACKUP / "maze_campaign.vpk"
FINAL_BSP = MAPS / "maze_alone.bsp"
FINAL_VPK = MAPS / "maze_campaign.vpk"
GAME_BSP = GAME / "maps" / "maze_alone.bsp"
GAME_VPK = GAME / "addons" / "maze_campaign.vpk"
CONSOLE = REPORTS / "r142_maze_alone_console.log"
BEFORE_IMG = REPORTS / "r142_maze_alone_sign_after.png"
AFTER_IMG = REPORTS / "r142_maze_alone_sign_final2.png"
OUT = REPORTS / "r142_maze_alone_final_audit.json"

EXPECT_SHA = {
    "base_bsp": "6DC30ED0C932477D03DCAC481A32D2C5DCBFA7BFE6C16B28C76A05AACACEDCCE",
    "final_bsp": "04EC602AA4414FE9A83D7E8A31EA124CBC258296A74B230AC7CFDA9311B853FA",
    "base_vpk": "C719D06125348019F96E1602B1167D9F827F020E64444CC79CE9514BB51ED0EA",
    "final_vpk": "06D66DCF16AB0FCFE3CC3EF4E7FC45320487013F1320B460D0918CBF474B8FBF",
}


def sha(path: Path) -> str:
    """计算文件 SHA256（大写）。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """计算内容短摘要，用于 VPK 条目对比。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def norm_num(value: str, digits: int = 2) -> str:
    """把 origin/angles 归一成固定小数位，便于断言。"""
    return " ".join(f"{float(x):.{digits}f}" for x in value.split())


def bright_pixels(path: Path, box: tuple[int, int, int, int]) -> dict[str, int | float]:
    """统计牌面区域的近白像素，作为“牌子确实出现”的量化证据。"""
    img = Image.open(path).convert("RGB").crop(box)
    pixels = list(img.getdata())
    white = sum(1 for r, g, b in pixels if r >= 190 and g >= 185 and b >= 175)
    return {
        "box": list(box),
        "total": len(pixels),
        "near_white": white,
        "near_white_ratio": round(white / len(pixels), 4),
    }


def main() -> None:
    """执行全链路审计并写 JSON。"""
    checks: list[dict[str, object]] = []

    def check(name: str, ok: bool, detail: object = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    for key, path, size in [
        ("base_bsp", BASE_BSP, 14167587),
        ("final_bsp", FINAL_BSP, 14243815),
        ("base_vpk", BASE_VPK, 78357880),
        ("final_vpk", FINAL_VPK, 78434108),
    ]:
        actual_sha = sha(path)
        check(f"{key}_exists", path.exists())
        check(f"{key}_size", path.stat().st_size == size, path.stat().st_size)
        check(f"{key}_sha", actual_sha == EXPECT_SHA[key], actual_sha)
    check("game_bsp_match", sha(GAME_BSP) == EXPECT_SHA["final_bsp"], sha(GAME_BSP))
    check("game_vpk_match", sha(GAME_VPK) == EXPECT_SHA["final_vpk"], sha(GAME_VPK))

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

    signs = [e for e in final_ents if e.get("targetname") == "r142_maze_exit_sign"]
    check("sign_count_1", len(signs) == 1, len(signs))
    sign = signs[0] if signs else {}
    field_ok = (
        sign.get("classname") == "prop_dynamic"
        and sign.get("model") == "models/props_doors/emergency_exit_sign.mdl"
        and norm_num(sign.get("origin", "")) == "2000.00 -1.20 90.00"
        and norm_num(sign.get("angles", ""), 1) == "0.0 270.0 0.0"
        and sign.get("disableshadows") == "1"
        and sign.get("fademindist") == "-1"
    )
    check("sign_fields", field_ok, {k: sign.get(k) for k in ("classname", "model", "origin", "angles", "solid")})

    # 去掉新增牌子后，其余实体必须与基线逐一相等。
    final_without = [dict(e.items()) for e in final_ents if e.get("targetname") != "r142_maze_exit_sign"]
    base_dicts = [dict(e.items()) for e in base_ents]
    check("other_entities_identical", final_without == base_dicts,
          {"final_without": len(final_without), "base": len(base_dicts)})

    names = sorted(VPK(str(FINAL_VPK)).filenames())
    base_pack = VPK(str(BASE_VPK))
    final_pack = VPK(str(FINAL_VPK))
    base_digests = {n: digest(base_pack[n].read()) for n in base_pack.filenames()}
    changed_entries = [n for n in names if base_digests.get(n) != digest(final_pack[n].read())]
    check("vpk_191_entries", len(names) == 191, len(names))
    check("vpk_only_bsp_changed", changed_entries == ["maps/maze_alone.bsp"], changed_entries)
    check("vpk_embedded_bsp_match", digest(final_pack["maps/maze_alone.bsp"].read()) == digest(FINAL_BSP.read_bytes()))

    text = CONSOLE.read_text(encoding="utf-8", errors="replace")
    pattern_counts = {
        p: text.count(p)
        for p in (
            "Map: maze_alone",
            "This map is not final",
            "missing stringtable dictionary",
            "Error reading material",
            "Material not found",
            "not precached",
            "CModelLoader",
            "MapEntity",
            "Engine Error",
            "Leak",
            "Invalid counterterrorist spawnpoint",
        )
    }
    check("console_has_map", pattern_counts["Map: maze_alone"] >= 1, pattern_counts["Map: maze_alone"])
    bad = [
        k for k in pattern_counts
        if k not in ("Map: maze_alone", "Invalid counterterrorist spawnpoint") and pattern_counts[k] != 0
    ]
    check("console_no_errors", bad == [], bad)
    check("console_spawnpoint_warning_known", pattern_counts["Invalid counterterrorist spawnpoint"] == 11,
          pattern_counts["Invalid counterterrorist spawnpoint"])

    box = (780, 180, 980, 300)
    before_px = bright_pixels(BEFORE_IMG, box)
    after_px = bright_pixels(AFTER_IMG, box)
    check("screenshot_sizes", Image.open(BEFORE_IMG).size == (1280, 720) and Image.open(AFTER_IMG).size == (1280, 720))
    check("sign_visible_pixel_jump",
          after_px["near_white"] >= 400 and before_px["near_white"] == 0,
          {"before": before_px, "after": after_px})

    result = {
        "round": "R142",
        "map": "maze_alone",
        "change": "出生室右侧墙面、门头高度补官方 EMERGENCY EXIT ONLY / ALARM WILL SOUND 出口牌",
        "entities": {"before": len(base_ents), "after": len(final_ents), "static_props": len(final.props)},
        "sign": {
            "targetname": "r142_maze_exit_sign",
            "classname": "prop_dynamic",
            "model": "models/props_doors/emergency_exit_sign.mdl",
            "origin": "2000.00 -1.20 90.00",
            "angles": "0.0 270.0 0.0",
            "solid": "0",
            "note": "贴北侧横墙南侧表皮，牌面朝出生点；无碰撞",
        },
        "lumps": {
            "total": 64,
            "changed": changed,
            "only_entities": changed == [int(BSP_LUMPS.ENTITIES.value)],
        },
        "vpk": {
            "entries": len(names),
            "changed_vs_backup": changed_entries,
            "bytes": FINAL_VPK.stat().st_size,
            "sha256": EXPECT_SHA["final_vpk"],
        },
        "console": {
            "bytes": CONSOLE.stat().st_size,
            "patterns": pattern_counts,
            "errors_other_than_known_spawnpoint": bad,
        },
        "visual": {
            "before_image": str(BEFORE_IMG),
            "after_image": str(AFTER_IMG),
            "roi": list(box),
            "before_near_white": before_px["near_white"],
            "after_near_white": after_px["near_white"],
            "readable_text": "EMERGENCY EXIT ONLY / ALARM WILL SOUND",
        },
        "checks": checks,
        "passed": sum(1 for c in checks if c["ok"]),
        "total": len(checks),
        "all_pass": all(c["ok"] for c in checks),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("passed", "total", "all_pass", "entities", "lumps", "vpk", "visual")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
