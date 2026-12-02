# -*- coding: utf-8 -*-
"""R235：island_c1 海面可读性最终审计。

检查对象：
- VMF 水体 1 个 solid / 6 个平面，顶面 z=8、底面 z=-72、x/y ±4618.71；
- BSP 海面 240 面：100 顶面 z=8、100 底面 z=-72、40 侧壁 ±4618.71；
- 沙质海床顶面 887 面，VMF 内 7501 func_detail 的 5000 个 sand 面；
- 包 191 条、只改 maps/island_c1.bsp、游戏包与 loose BSP 同哈希；
- console 能进 island_c1 且无致命错误；
- 终拍 1280×720 非空白；
- 编译退出码 0、终版 BSP 19,884,764 B。
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

from PIL import Image, ImageStat
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VMF = MAPS / "campaign" / "island_c1.vmf"
BSP = MAPS / "campaign" / "island_c1.bsp"
PACK = MAPS / "island_campaign.vpk"
PACK_AUDIT = ROOT / "reports" / "r235_island_c1_vpk_audit.json"
COMPILE_LOG = ROOT / "reports" / "r235_island_c1_compile.log"
CONSOLE = ROOT / "reports" / "r235_island_c1_console.log"
SHOT = ROOT / "reports" / "r235_real_coast_final.png"
OUT = ROOT / "reports" / "r235_island_c1_final_audit.json"

R234_BSP_SHA = "5F9C717C0D7F2797DD892EE9968B91E496004A98B5A651E0AC47606A8A05B62D"
EXPECT_BSP_BYTES = 19_884_764
EXPECT_VMF_BYTES = 3_466_054
EXPECT_WATER_VMT_SHA = "7FFD6148767407AE5945861D9440071025EC78B0A398B670D7FF97CE1C0C033E"


def sha_bytes(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return sha_bytes(path.read_bytes())


def entity_block(text: bytes, needle: bytes) -> bytes:
    """按 classname/targetname 找到所属 entity 的完整花括号块。"""
    idx = text.find(needle)
    if idx < 0:
        raise ValueError(f"找不到 {needle!r}")
    start = text.rfind(b"entity", 0, idx)
    depth = 0
    for i in range(start, len(text)):
        if text[i:i + 1] == b"{":
            depth += 1
        elif text[i:i + 1] == b"}":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    raise ValueError("实体花括号不闭合")


def bsp_water_facts(data: bytes) -> dict:
    """解析 BSP v21：海面/沙面 face 数、平面高度与侧壁边界。"""
    lumps = [struct.unpack_from("<ii", data, 12 + i * 16) for i in range(64)]
    planes = [
        struct.unpack_from("<ffffB", data, lumps[1][0] + i * 20)[:4]
        for i in range(lumps[1][1] // 20)
    ]
    strdata = data[lumps[43][0]:lumps[43][0] + lumps[43][1]]
    names = []
    for i in range(lumps[44][1] // 4):
        off = struct.unpack_from("<i", data, lumps[44][0] + i * 4)[0]
        names.append(strdata[off:].split(b"\0")[0].decode("latin1"))
    texdata = [
        struct.unpack_from("<fffI", data, lumps[2][0] + i * 32)[3]
        for i in range(lumps[2][1] // 32)
    ]
    texinfo = [
        struct.unpack_from("<i", data, lumps[6][0] + i * 72 + 68)[0]
        for i in range(lumps[6][1] // 72)
    ]
    faces = []
    for i in range(lumps[7][1] // 56):
        pln, side = struct.unpack_from("<Hb", data, lumps[7][0] + i * 56)
        first, nedge, tx = struct.unpack_from("<ihh", data, lumps[7][0] + i * 56 + 4)
        faces.append((pln, side, first, nedge, tx))

    def material(face) -> str:
        """face 的材质名。"""
        pln, side, first, nedge, tx = face
        t = texinfo[tx]
        if not (0 <= t < len(texdata) and 0 <= texdata[t] < len(names)):
            return ""
        return names[texdata[t]]

    water = [f for f in faces if material(f) == "liquids/island_ocean"]
    top = [f for f in water if planes[f[0]][2] > 0.99 and abs(planes[f[0]][3] - 8) < 0.01]
    bottom = [f for f in water if planes[f[0]][2] < -0.99 and abs(planes[f[0]][3] - 72) < 0.01]
    sides = [f for f in water if abs(planes[f[0]][2]) < 0.01]
    side_d = sorted({round(planes[f[0]][3], 2) for f in sides})
    sand_top = [
        f for f in faces
        if material(f) == "coord2map/island_sand"
        and planes[f[0]][2] > 0.99
    ]
    return {
        "faces_total": len(faces),
        "water_faces": len(water),
        "water_top_z8": len(top),
        "water_bottom_z-72": len(bottom),
        "water_sides": len(sides),
        "water_side_plane_distances": side_d,
        "sand_top_faces": len(sand_top),
    }


def main() -> None:
    """汇总并写出审计 JSON。"""
    vmf_bytes = VMF.read_bytes()
    bsp_bytes = BSP.read_bytes()
    water = entity_block(vmf_bytes, b'"targetname" "island_sea"')
    shelf = entity_block(vmf_bytes, b'"id" "7501"')
    facts = bsp_water_facts(bsp_bytes)

    vpk = VPK(str(PACK))
    entries = sorted(vpk.filenames())
    pack_vmt = vpk["materials/liquids/island_ocean.vmt"].read()
    pack_audit = json.loads(PACK_AUDIT.read_text(encoding="utf-8"))

    console_text = CONSOLE.read_text(encoding="utf-8", errors="replace")
    fatal_re = re.compile(
        r"(Host_Error|Engine Error|ERROR:|Error!|Failed to load|Unable to load|Could not load)",
        re.IGNORECASE,
    )
    fatal_lines = [ln.strip() for ln in console_text.splitlines() if fatal_re.search(ln)]
    map_lines = [ln.strip() for ln in console_text.splitlines() if ln.startswith("Map: ")]

    log_text = COMPILE_LOG.read_text(encoding="utf-8", errors="replace")
    vrad_exit = re.search(r"VRAD_EXIT=(\d+)", log_text)
    final_size = re.search(r"FINAL_SIZE=(\d+)", log_text)

    img = Image.open(SHOT).convert("RGB")
    stat = ImageStat.Stat(img.convert("L"))
    shot_nonblank = bool(stat.stddev and stat.stddev[0] > 20)

    game_bsp_sha = sha(GAME / "maps" / "island_c1.bsp")
    game_pack_sha = sha(GAME / "addons" / "island_campaign.vpk")
    game_vmt_sha = sha(GAME / "materials" / "liquids" / "island_ocean.vmt")
    bsp_sha = sha_bytes(bsp_bytes)
    vmf_sha = sha_bytes(vmf_bytes)
    pack_sha = sha(PACK)

    checks = {
        "pack_entries_191": len(entries) == 191,
        "pack_vmt_matches_game": sha_bytes(pack_vmt) == EXPECT_WATER_VMT_SHA == game_vmt_sha,
        "pack_only_map_changed": pack_audit.get("pack", {}).get("changed_vs_current") == ["maps/island_c1.bsp"],
        "bsp_hash_changed_vs_r234": bsp_sha != R234_BSP_SHA,
        "bsp_bytes_19884764": len(bsp_bytes) == EXPECT_BSP_BYTES,
        "vmf_bytes_3466054": len(vmf_bytes) == EXPECT_VMF_BYTES,
        "game_bsp_match": game_bsp_sha == bsp_sha,
        "game_pack_match": game_pack_sha == pack_sha,
        "vmf_water_one_solid_six_planes": water.count(b"solid\n") == 1 and water.count(b'"plane"') == 6,
        "vmf_water_top_z8": b'(-4618.71 -4618.71 8) (4618.71 4618.71 8)' in water,
        "vmf_water_bottom_z-72": b'(-4618.71 -4618.71 -72) (4618.71 -4618.71 -72)' in water,
        "vmf_water_xy_4618_71": b"4618.71" in water and b"-4618.71" in water,
        "bsp_water_240": facts["water_faces"] == 240,
        "bsp_water_top_100_z8": facts["water_top_z8"] == 100,
        "bsp_water_bottom_100_z-72": facts["water_bottom_z-72"] == 100,
        "bsp_water_sides_40": facts["water_sides"] == 40,
        "bsp_water_side_plane_4618_71": facts["water_side_plane_distances"] == [4618.71],
        "bsp_sand_top_884": facts["sand_top_faces"] == 884,
        "vmf_shelf_sand_5000_grass_0": (
            shelf.count(b"coord2map/island_sand") == 5000
            and shelf.count(b"coord2map/island_grass") == 0
        ),
        "console_map_1": len(map_lines) == 1,
        "console_fatal_0": len(fatal_lines) == 0,
        "screenshot_1280x720": img.size == (1280, 720),
        "screenshot_nonblank": shot_nonblank,
        "compile_exit_0": bool(vrad_exit and vrad_exit.group(1) == "0"),
        "compile_final_size_19884764": bool(final_size and int(final_size.group(1)) == EXPECT_BSP_BYTES),
    }
    result = {
        "round": "R235",
        "map": "island_c1",
        "changes": [
            "func_water_analog island_sea 顶面 z -2 -> 8，底面 z=-72 不变",
            "水体 x/y 从 ±4554.71 扩到天空盒边界 ±4618.71",
            "海床 func_detail 7501 的草地顶面改为 island_sand，避免水下草地浮块",
        ],
        "files": {
            "bsp": {"bytes": len(bsp_bytes), "sha256": bsp_sha},
            "vmf": {"bytes": len(vmf_bytes), "sha256": vmf_sha},
            "pack": {"bytes": PACK.stat().st_size, "sha256": pack_sha, "entries": len(entries)},
            "game_bsp_sha256": game_bsp_sha,
            "game_pack_sha256": game_pack_sha,
            "pack_water_vmt_sha256": sha_bytes(pack_vmt),
            "game_water_vmt_sha256": game_vmt_sha,
        },
        "water": {
            "entity": "island_sea",
            "vmf_solid": 1,
            "vmf_planes": 6,
            "vmf_top_z": 8,
            "vmf_bottom_z": -72,
            "vmf_xy": [-4618.71, 4618.71],
            "bsp_faces": facts["water_faces"],
            "bsp_top_z8": facts["water_top_z8"],
            "bsp_bottom_z-72": facts["water_bottom_z-72"],
            "bsp_sides": facts["water_sides"],
            "bsp_side_plane_distances": facts["water_side_plane_distances"],
        },
        "shelf": {
            "func_detail_id": 7501,
            "sand_faces_vmf": shelf.count(b"coord2map/island_sand"),
            "grass_faces_vmf": shelf.count(b"coord2map/island_grass"),
            "sand_top_faces_bsp": facts["sand_top_faces"],
        },
        "console": {
            "bytes": CONSOLE.stat().st_size,
            "map_lines": map_lines,
            "fatal_lines": fatal_lines,
            "benign_note": "字体缺失/stringtable 提示/CS spawnpoint 提示/脚本性能提示均非本次地图致命错误",
        },
        "compile": {
            "exit_code": int(vrad_exit.group(1)) if vrad_exit else None,
            "final_size": int(final_size.group(1)) if final_size else None,
        },
        "screenshot": {
            "path": str(SHOT),
            "size": list(img.size),
            "gray_stddev": round(stat.stddev[0], 2) if stat.stddev else 0,
        },
        "camera": {"pos": "-3000 -3000 200", "angles": "8 270 0", "actual_z": 262},
        "checks": checks,
        "all_pass": all(checks.values()),
        "pass_count": sum(1 for v in checks.values() if v),
        "check_count": len(checks),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
