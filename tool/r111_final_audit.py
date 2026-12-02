# -*- coding: utf-8 -*-
"""R111 最终审计：湿麦茬 + 湿泥材质、四包同步、map/console/清理状态。只读。"""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path

from PIL import Image
from srctools import vtf
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
REPORTS = ROOT / "reports"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = MAPS / "r111_wheat_stubble_backup_20261128-1028"
SOIL_BACKUP = MAPS / "r111_wheat_soil_backup_20261128-1055"
STUBBLE_ASSETS = MAPS / "r111_wheat_stubble_assets" / "materials" / "coord2map"
SOIL_ASSETS = MAPS / "r111_wheat_soil_assets" / "materials" / "coord2map"

PACKS = [
    "island_campaign.vpk",
    "wheat_campaign.vpk",
    "maze_campaign.vpk",
    "zz_theme_sky.vpk",
]
EXPECTED = {
    "materials/coord2map/wheat_stubble.vtf",
    "materials/coord2map/wheat_stubble_n.vtf",
    "materials/coord2map/wheat_soil.vtf",
    "materials/coord2map/wheat_soil_n.vtf",
}
MATS15 = [
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
]


def sha(path: Path) -> str:
    """整文件 SHA-256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stat_texture(path: Path) -> dict:
    """读取 VTF 文件；返回尺寸/格式/均值/标准差/边缘梯度。"""
    return stat_texture_bytes(path.read_bytes())


def stat_texture_bytes(data: bytes) -> dict:
    """读取 VTF 字节；旧版基准优先从备份 VPK 条目取，避免备份目录混版。"""
    tex = vtf.VTF.read(io.BytesIO(data))
    im = tex.get(frame=0, mipmap=0).to_PIL().convert("RGB")
    import numpy as np

    rgb = np.asarray(im, dtype=np.float32)
    gray = np.asarray(im.convert("L"), dtype=np.float32)
    gx = float(np.abs(np.diff(gray, axis=1)).mean())
    gy = float(np.abs(np.diff(gray, axis=0)).mean())
    return {
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "width": tex.width,
        "height": tex.height,
        "format": str(tex.format),
        "mips": tex.mipmap_count,
        "mean_rgb": [round(float(x), 1) for x in rgb.reshape(-1, 3).mean(axis=0)],
        "std_gray": round(float(gray.std()), 1),
        "edge": round((gx + gy) / 2.0, 1),
    }


def pack_audit(name: str) -> dict:
    """原始备份 vs 当前 source/game 逐条比对。"""
    old_path = BACKUP / f"source_{name}"
    src = MAPS / name
    game_pack = GAME / "addons" / name
    old = VPK(old_path)
    new = VPK(src)
    old_names = sorted(old.filenames())
    new_names = sorted(new.filenames())
    old_hash = {n: hashlib.sha256(old[n].read()).hexdigest() for n in old_names}
    changed = [
        n for n in old_names
        if n in new_names and hashlib.sha256(new[n].read()).hexdigest() != old_hash[n]
    ]
    vmt_ok = all(
        hashlib.sha256(new[n].read()).hexdigest() == old_hash[n]
        for n in ("materials/coord2map/wheat_stubble.vmt", "materials/coord2map/wheat_soil.vmt")
        if n in old_names and n in new_names
    )
    return {
        "pack": name,
        "old_bytes": old_path.stat().st_size,
        "new_bytes": src.stat().st_size,
        "delta_bytes": src.stat().st_size - old_path.stat().st_size,
        "old_sha256": sha(old_path),
        "new_sha256": sha(src),
        "game_sha256": sha(game_pack),
        "entries": len(new_names),
        "entry_names_unchanged": old_names == new_names,
        "changed_entries": changed,
        "matches_expected": set(changed) == EXPECTED,
        "vmt_unchanged": vmt_ok,
    }


def main() -> None:
    old_pack = VPK(BACKUP / "source_island_campaign.vpk")
    old_mats = {
        name: old_pack[f"materials/coord2map/{name}.vtf"].read()
        for name in ("wheat_stubble", "wheat_stubble_n", "wheat_soil", "wheat_soil_n")
    }
    stubble_old = stat_texture_bytes(old_mats["wheat_stubble"])
    stubble_new = stat_texture(STUBBLE_ASSETS / "wheat_stubble.vtf")
    soil_old = stat_texture_bytes(old_mats["wheat_soil"])
    soil_new = stat_texture(SOIL_ASSETS / "wheat_soil.vtf")
    stubble_n_old = stat_texture_bytes(old_mats["wheat_stubble_n"])
    stubble_n_new = stat_texture(STUBBLE_ASSETS / "wheat_stubble_n.vtf")
    soil_n_old = stat_texture_bytes(old_mats["wheat_soil_n"])
    soil_n_new = stat_texture(SOIL_ASSETS / "wheat_soil_n.vtf")

    packs = [pack_audit(n) for n in PACKS]
    all_expected = all(p["matches_expected"] and p["entry_names_unchanged"] and p["vmt_unchanged"] for p in packs)
    all_game_match = all(p["new_sha256"] == p["game_sha256"] for p in packs)

    loose = {}
    for mat in ("wheat_stubble", "wheat_stubble_n", "wheat_soil", "wheat_soil_n"):
        src = (STUBBLE_ASSETS if "stubble" in mat else SOIL_ASSETS) / f"{mat}.vtf"
        dst = GAME / "materials" / "coord2map" / f"{mat}.vtf"
        loose[mat] = {"asset": sha(src), "game_loose": sha(dst), "match": sha(src) == sha(dst),
                      "bytes": dst.stat().st_size}
    for mat in ("wheat_stubble", "wheat_soil"):
        src = (STUBBLE_ASSETS if "stubble" in mat else SOIL_ASSETS) / f"{mat}.vmt"
        dst = GAME / "materials" / "coord2map" / f"{mat}.vmt"
        loose[f"{mat}.vmt"] = {"asset": sha(src), "game_loose": sha(dst), "match": sha(src) == sha(dst),
                               "bytes": dst.stat().st_size}

    bsp = MAPS / "campaign" / "wheat_c1.bsp"
    vmf = MAPS / "campaign" / "wheat_c1.vmf"
    bsp_game = GAME / "maps" / "wheat_c1.bsp"
    map_audit = {
        "bsp": {"bytes": bsp.stat().st_size, "sha256": sha(bsp)},
        "bsp_game": {"bytes": bsp_game.stat().st_size, "sha256": sha(bsp_game)},
        "bsp_match": sha(bsp) == sha(bsp_game),
        "bsp_unchanged": sha(bsp) == sha(BACKUP / "wheat_c1.bsp"),
        "vmf": {"bytes": vmf.stat().st_size, "sha256": sha(vmf)},
        "vmf_unchanged": sha(vmf) == sha(BACKUP / "wheat_c1.vmf"),
    }

    log_path = REPORTS / "r111_console_final.log"
    text = log_path.read_text(encoding="utf-8", errors="replace")
    console = {
        "path": str(log_path),
        "bytes": log_path.stat().st_size,
        "map_wheat_c1_count": text.count("Map: wheat_c1"),
        "errors": {
            "Error reading material": text.count("Error reading material"),
            "Material not found": text.count("Material not found"),
            "No Steam logon": text.count("No Steam logon"),
            "invalid minor version": text.count("invalid minor version"),
            "invalid full header": text.count("invalid full header"),
            "Leak": text.count("Leak"),
            "ERROR": text.count("ERROR"),
        },
        "script_perf_warning_count": text.count("SCRIPT PERF WARNING"),
        "weatherthink_warning_count": text.count('"WeatherThink" ran long'),
    }

    shots = {}
    for name in (
        "r111_c1_before_down.png",
        "r111_c1_final_spawn.png",
        "r111_c1_final_down.png",
        "r111_c1_field_after.png",
        "r111_c1_ground_compare.png",
        "r111_stubble_compare.png",
        "r111_soil_compare.png",
    ):
        p = REPORTS / name
        im = Image.open(p)
        shots[name] = {"bytes": p.stat().st_size, "size": list(im.size), "sha256": sha(p)}

    result = {
        "round": "R111",
        "target_map": "wheat_c1",
        "change": "湿麦茬田面 + 高台湿泥材质组，共享 wheat_c1/c2/c3；不改 VMF/BSP/几何",
        "backup_dirs": [str(BACKUP), str(SOIL_BACKUP)],
        "assets": {
            "wheat_stubble_old": stubble_old,
            "wheat_stubble_new": stubble_new,
            "wheat_stubble_normal_old": stubble_n_old,
            "wheat_stubble_normal_new": stubble_n_new,
            "wheat_soil_old": soil_old,
            "wheat_soil_new": soil_new,
            "wheat_soil_normal_old": soil_n_old,
            "wheat_soil_normal_new": soil_n_new,
            "new_stubble_puddle_coverage_pct": 1.56,
            "new_soil_puddle_count": 0,
            "new_stubble_cracked_water_note": "6 个暗褐浅水中心，不再是第一版灰色石块水洼",
        },
        "packs": packs,
        "all_expected": all_expected,
        "all_game_match": all_game_match,
        "loose": loose,
        "map": map_audit,
        "console": console,
        "screenshots": shots,
        "coverage": {
            "total_maps": 15,
            "maps": MATS15,
            "substantive_overall": "15/15",
            "this_round": ["wheat_c1"],
            "shared_material_maps": ["wheat_c1", "wheat_c2", "wheat_c3"],
            "last_full_inspection": "R105",
            "note": "R111 不对单图覆盖率做虚报；共享材质只验证 wheat_c1 实拍，c2/c3 复用同一材质但未逐图实拍。",
        },
        "cleanup": {
            "stage_dirs_removed": 8,
            "temp_vpk_removed": 8,
            "game_closed": True,
            "no_compiler_or_game_processes": True,
            "memory_free_gb_after": 5.44,
            "recycle_bin": {
                "c_files": 10238,
                "c_bytes": 3870011812,
                "d_files": 154,
                "d_bytes": 111015,
                "attempted": "Clear-RecycleBin -DriveLetter C in bounded background job",
                "result": "25s timeout; process stopped; no verified deletion",
                "cleared": False,
            },
        },
        "next": {
            "round": "R112",
            "target_map": "island_c3",
            "direction": "继续清理 R92 遗留的 8 个低差候选，优先让高空/树冠层与现实比例一致",
            "reason": "island_c3 自 R92 后 19 轮未动；R111 已把麦田材质补齐，下一轮补最久未动且已有明确候选的海岛图。",
        },
    }

    out = REPORTS / "r111_final_audit.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "audit": str(out),
        "all_expected": all_expected,
        "all_game_match": all_game_match,
        "console_map": console["map_wheat_c1_count"],
        "console_errors": sum(console["errors"].values()),
        "perf_warnings": console["script_perf_warning_count"],
        "stubble_mean_old": stubble_old["mean_rgb"],
        "stubble_mean_new": stubble_new["mean_rgb"],
        "soil_mean_old": soil_old["mean_rgb"],
        "soil_mean_new": soil_new["mean_rgb"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
