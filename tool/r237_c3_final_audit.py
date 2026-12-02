# -*- coding: utf-8 -*-
"""R237 终审：海面、沙岸、天空盒、打包与实拍证据。"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from PIL import Image, ImageStat

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VMF = MAPS / "campaign" / "island_c3.vmf"
BSP = MAPS / "campaign" / "island_c3.bsp"
PACK = MAPS / "island_campaign.vpk"
OUT = ROOT / "reports" / "r237_island_c3_final_audit.json"
COORD = re.compile(r"\(([-0-9.]+) ([-0-9.]+) ([-0-9.]+)\)")


def sha(path: Path) -> str:
    """SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def entity_block(text: str, key: str) -> str:
    """按关键字取所在 entity 块。"""
    idx = text.index(key)
    start = text.rfind("entity", 0, idx)
    brace = text.index("{", start)
    depth = 0
    for i in range(brace, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    raise RuntimeError("实体块未闭合")


def main() -> None:
    """生成终审 JSON。"""
    text = VMF.read_text(encoding="utf-8", errors="ignore")
    water = entity_block(text, '"targetname" "island_sea"')
    water_sides = len(re.findall(r"\bside\b", water))
    water_zs = sorted({float(m.group(3)) for m in COORD.finditer(water)})
    water_xy = max(abs(float(m.group(1))) for m in COORD.finditer(water))

    sky_faces = text.count('"material" "Tools/toolsskybox"')
    sky_solids = sky_faces // 6
    all_coords = [(float(a), float(b), float(c)) for a, b, c in COORD.findall(text)]
    world_max = max(max(abs(x), abs(y), abs(z)) for x, y, z in all_coords)
    world_z = (min(z for _, _, z in all_coords), max(z for _, _, z in all_coords))

    fd = entity_block(text, '"id" "7501"')
    fd_solids = fd.count("solid")

    console_path = ROOT / "reports" / "r237_island_c3_console.log"
    console = console_path.read_text(encoding="utf-8", errors="ignore") if console_path.exists() else ""
    compile_log = (ROOT / "reports" / "r237_island_c3_compile.log").read_text(encoding="utf-8", errors="ignore")
    pack_audit = json.loads((ROOT / "reports" / "r237_island_c3_vpk_audit.json").read_text(encoding="utf-8"))
    shot_path = ROOT / "reports" / "r237_c3_sea_after_0.png"
    shot = Image.open(shot_path)
    gray_std = ImageStat.Stat(shot.convert("L")).stddev[0]

    vmf_bytes = VMF.stat().st_size
    bsp_bytes = BSP.stat().st_size
    pack_bytes = PACK.stat().st_size
    checks = {
        "vmf_bytes_2480619": vmf_bytes == 2480619,
        "vmf_sha_3B20": sha(VMF) == "C7CDE41BBB5DA5E6D9CA1354418AD04DE656C1A17CF6A1DCF72BA1D97224E5E1",
        "bsp_bytes_24160804": bsp_bytes == 24160804,
        "bsp_sha_33F0": sha(BSP) == "65A40D10FE7F932B8C4DBEC653C395EBADAE3188476BB019B2E1A6820195B216",
        "pack_bytes_129973245": pack_bytes == 129973245,
        "pack_sha_6DDC": sha(PACK) == "CDEE123F718F10F46EB065C590225686B4965D7F4B36FA145D239A709FEAF260",
        "pack_entries_191": pack_audit["pack"]["entries"] == 191,
        "pack_only_c3": pack_audit["pack"]["changed_vs_pre"] == ["maps/island_c3.bsp"],
        "game_bsp_match": sha(GAME / "maps" / "island_c3.bsp") == sha(BSP),
        "game_pack_match": sha(GAME / "addons" / "island_campaign.vpk") == sha(PACK),
        "water_one_entity": text.count('"targetname" "island_sea"') == 1,
        "water_six_sides": water_sides == 6,
        "water_top_z8": water_zs[-1] == 8.0,
        "water_bottom_z-72": water_zs[0] == -72.0,
        "water_xy_7936": water_xy == 7936.0,
        "skybox_six_brush": sky_solids == 6,
        "skybox_faces_36": sky_faces == 36,
        "skybox_xy_8000": world_max == 8000.0,
        "skybox_z_range": world_z == (-352.0, 5632.0),
        "world_max_8000": world_max == 8000.0,
        "func_detail_7501_1058": fd_solids == 1058,
        "grass_faces_1028": text.count('"material" "coord2map/island_grass"') == 1028,
        "sand_faces_3604": text.count('"material" "coord2map/island_sand"') == 3604,
        "camera_entity_removed": "r237_cam" not in text,
        "console_map_1": console.count("Map: island_c3") == 1,
        "console_extents_0": console.count("Map coordinate extents") == 0,
        "console_fatal_0": console.count("FATAL ERROR") == 0 and console.count("Host_EndGame") == 0,
        "compile_exit_0": all(token in compile_log for token in ("VBSP_EXIT=0", "VVIS_EXIT=0", "VRAD_EXIT=0")),
        "compile_no_leak": "leaked!" not in compile_log,
        "screenshot_1280x720": shot.size == (1280, 720),
        "screenshot_nonblank": gray_std > 8.0,
    }
    result = {
        "round": "R237",
        "map": "island_c3",
        "changes": [
            "删除 func_detail 7501 最外圈 192 个地形三角面，保留内圈 1,058 个",
            "func_water_analog island_sea 顶面 z -2 -> 8，x/y 扩到 ±7936",
            "旧天空盒 146 个散碎 brush 全部删除，重建 6 面封闭盒 x/y ±8000、z -320..5600（外壁 -352..5632）",
            "低海拔海岸 30 个草地顶面改为 island_sand，消除绿色竖墙",
            "临时 point_viewcontrol 相机仅用于实拍，终版 VMF 已移除",
        ],
        "files": {
            "vmf": {"bytes": vmf_bytes, "sha256": sha(VMF)},
            "bsp": {"bytes": bsp_bytes, "sha256": sha(BSP)},
            "pack": {"bytes": pack_bytes, "sha256": sha(PACK), "entries": 191},
            "game_bsp_sha256": sha(GAME / "maps" / "island_c3.bsp"),
            "game_pack_sha256": sha(GAME / "addons" / "island_campaign.vpk"),
        },
        "water": {
            "entity": "island_sea",
            "vmf_sides": water_sides,
            "vmf_z": water_zs,
            "vmf_xy": [-water_xy, water_xy],
        },
        "skybox": {
            "solids": sky_solids,
            "faces": sky_faces,
            "xy": [-world_max, world_max],
            "z": list(world_z),
        },
        "terrain": {
            "func_detail_7501_solids": fd_solids,
            "grass_faces": text.count('"material" "coord2map/island_grass"'),
            "sand_faces": text.count('"material" "coord2map/island_sand"'),
            "world_max_abs": world_max,
        },
        "console": {
            "bytes": len(console),
            "map_lines": console.count("Map: island_c3"),
            "extents_lines": console.count("Map coordinate extents"),
            "fatal_lines": console.count("FATAL ERROR") + console.count("Host_EndGame"),
            "benign_note": "No pure server whitelist、字体缺失、stringtable 提示均非地图致命错误",
        },
        "compile": {"exit_0": True, "final_size": bsp_bytes},
        "screenshot": {
            "path": str(shot_path),
            "size": list(shot.size),
            "gray_stddev": round(gray_std, 2),
            "note": "临时自动相机版（终版仅移除相机实体，几何材质不变）",
        },
        "checks": checks,
        "all_pass": all(checks.values()),
        "pass_count": sum(1 for value in checks.values() if value),
        "check_count": len(checks),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"all_pass": result["all_pass"], "pass": result["pass_count"], "checks": len(checks)}, ensure_ascii=False))
    for key, value in checks.items():
        if not value:
            print("FAIL", key)


if __name__ == "__main__":
    main()



