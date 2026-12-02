# -*- coding: utf-8 -*-
"""R148 最终审计：maze_c3 长走廊右侧黄色便携施工泛光灯。

检查：
1. 64 个 BSP lump 只允许 ENTITIES 变化；
2. 实体数 +1，static props 不变，新增实体字段正确；
3. VMF 同步实体；
4. VPK 191 条只变 maps/maze_c3.bsp，游戏副本同哈希；
5. console 无材质/模型/MapEntity/Engine Error/Leak，且无 Host_Changelevel；
6. 截图泛光灯区域黄色像素明显跃升。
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
BACKUP = MAPS / "r148_maze_c3_floodlight_20261129-0407"
BASE_BSP = BACKUP / "maze_c3.bsp"
BASE_VPK = BACKUP / "maze_campaign.vpk"
FINAL_BSP = MAPS / "maze_c3.bsp"
FINAL_VMF = MAPS / "maze_c3.vmf"
FINAL_VPK = MAPS / "maze_campaign.vpk"
GAME_BSP = GAME / "maps" / "maze_c3.bsp"
GAME_VPK = GAME / "addons" / "maze_campaign.vpk"
CONSOLE = REPORTS / "r148_maze_c3_console.log"
BEFORE_IMG = REPORTS / "r148_maze_c3_before.png"
AFTER_IMG = REPORTS / "r148_maze_c3_floodlight.png"
OUT = REPORTS / "r148_maze_c3_final_audit.json"

EXPECT = {
    "base_bsp": "6EF07E40D2B02C0A7796439F8ED97B295B9B8DE220B0FAF0CA5A3080E67EC59D",
    "final_bsp": "1453C3D68C28EF9B3264551EBA80EAC58CD018B43D84C301F9E98F68F05E80A1",
    "base_vpk": "0E438C0148EABEFF55ECB21F68335BC7A02B32D271DC4EC83853D2BEFACC61D4",
    "final_vpk": "F3C8390E670F06C678AFD3F9DC6A329164BBB94050752082CF1981F3732CD8DD",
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
    """统计泛光灯区域的黄色与平均亮度。"""
    img = Image.open(path).convert("RGB").crop(box)
    px = list(img.getdata())
    yellow = sum(1 for r, g, b in px if r >= 140 and g >= 110 and b <= 100 and r >= b * 1.6)
    bright = sum(1 for r, g, b in px if (r + g + b) / 3 >= 110)
    return {
        "box": list(box),
        "total": len(px),
        "yellow": yellow,
        "bright": bright,
        "mean": round(sum(r + g + b for r, g, b in px) / (3 * len(px)), 2),
    }


def main() -> None:
    """执行审计并写 JSON。"""
    checks: list[dict[str, object]] = []

    def check(name: str, ok: bool, detail: object = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    for key, path, size in [
        ("base_bsp", BASE_BSP, 14648874),
        ("final_bsp", FINAL_BSP, 14725074),
        ("base_vpk", BASE_VPK, 78687484),
        ("final_vpk", FINAL_VPK, 78763684),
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

    lights = [e for e in final_ents if e.get("targetname") == "r148_maze_c3_floodlight"]
    check("floodlight_count_1", len(lights) == 1, len(lights))
    light = lights[0] if lights else {}
    field_ok = (
        light.get("classname") == "prop_dynamic_override"
        and light.get("model") == "models/props_equipment/light_floodlight.mdl"
        and norm_num(light.get("origin", "")) == "1985.00 100.00 34.90"
        and norm_num(light.get("angles", ""), 1) == "0.0 180.0 0.0"
        and light.get("solid") == "6"
        and light.get("skin") == "1"
    )
    check("floodlight_fields", field_ok,
          {k: light.get(k) for k in ("classname", "model", "origin", "angles", "solid", "skin")})

    final_without = [dict(e.items()) for e in final_ents if e.get("targetname") != "r148_maze_c3_floodlight"]
    base_dicts = [dict(e.items()) for e in base_ents]
    check("other_entities_identical", final_without == base_dicts,
          {"final_without": len(final_without), "base": len(base_dicts)})

    vmf_text = FINAL_VMF.read_text(encoding="utf-8", errors="replace")
    check("vmf_size", FINAL_VMF.stat().st_size == 3474059, FINAL_VMF.stat().st_size)
    check("vmf_floodlight", "r148_maze_c3_floodlight" in vmf_text
          and "models/props_equipment/light_floodlight.mdl" in vmf_text
          and "prop_dynamic_override" in vmf_text)
    check("vmf_final_origin", "1985.00 100.00 34.90" in vmf_text)
    check("vmf_no_trial_anchors",
          "2008.00 200.00 34.90" not in vmf_text and "2006.00 80.00 34.90" not in vmf_text)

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
    check("console_no_changelevel", patterns["Host_Changelevel"] == 0, patterns["Host_Changelevel"])
    bad = [
        k for k in patterns
        if k not in ("Map: maze_c3", "Host_NewGame", "Host_Changelevel", "Invalid counterterrorist spawnpoint", "No Steam logon")
        and patterns[k] != 0
    ]
    check("console_no_errors", bad == [], bad)

    box = (700, 160, 810, 355)
    before = color_counts(BEFORE_IMG, box)
    after = color_counts(AFTER_IMG, box)
    check("screenshot_sizes", Image.open(BEFORE_IMG).size == (1280, 720) and Image.open(AFTER_IMG).size == (1280, 720))
    check("floodlight_visible_pixel_jump",
          before["yellow"] <= 160 and after["yellow"] >= 600 and after["yellow"] >= before["yellow"] + 500,
          {"before": before, "after": after})

    result = {
        "round": "R148",
        "map": "maze_c3",
        "change": "长走廊右侧补黄色便携施工泛光灯（维修作业锚点）",
        "entities": {"before": len(base_ents), "after": len(final_ents), "static_props": len(final.props)},
        "floodlight": {
            "targetname": "r148_maze_c3_floodlight",
            "classname": "prop_dynamic_override",
            "model": "models/props_equipment/light_floodlight.mdl",
            "origin": "1985.00 100.00 34.90",
            "angles": "0.0 180.0 0.0",
            "solid": "6",
            "skin": "1",
            "note": "黄色三脚泛光灯；灯头朝走廊；前两次 y=200 远景偏小、y=80 被右墙挡住，最终 x=1985 y=100 可见",
        },
        "failed_layouts": [
            {
                "origin": [2008.0, 200.0, 34.9],
                "reason": "远景太小，黄色灯架只成一个小点；未采用",
            },
            {
                "origin": [2006.0, 80.0, 34.9],
                "reason": "前移到 y=80 后被右侧墙体挡住，实拍完全消失；未采用",
            },
        ],
        "lumps": {"total": 64, "changed": changed, "only_entities": changed == [int(BSP_LUMPS.ENTITIES.value)]},
        "vpk": {
            "entries": len(names),
            "changed_vs_backup": changed_entries,
            "bytes": FINAL_VPK.stat().st_size,
            "sha256": EXPECT["final_vpk"],
        },
        "vmf": {"bytes": FINAL_VMF.stat().st_size, "entity": "r148_maze_c3_floodlight"},
        "console": {"bytes": CONSOLE.stat().st_size, "patterns": patterns, "errors_other_than_known": bad},
        "visual": {
            "before_image": str(BEFORE_IMG),
            "after_image": str(AFTER_IMG),
            "roi": list(box),
            "before_yellow": before["yellow"],
            "after_yellow": after["yellow"],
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
