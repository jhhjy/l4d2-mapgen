# -*- coding: utf-8 -*-
"""R108：审计 c3 办公楼立面材质替换与天空包覆盖结果。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image
from srctools import vtf
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = ROOT / "reports" / "compile_test" / "r108_skyscraper_c3"
OLD_VPK = ROOT / "maps" / "r108_zz_backup_20261128-0744" / "zz_theme_sky_source.vpk"
NEW_VPK = ROOT / "maps" / "zz_theme_sky.vpk"
OLD_MAT = ROOT / "maps" / "r108_city_facade_20261128-0740"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mean_rgb(im: Image.Image) -> list[float]:
    """RGB 三通道均值。"""
    data = list(im.convert("RGB").getdata())
    return [round(sum(p[i] for p in data) / len(data), 1) for i in range(3)]


def main() -> None:
    """生成 JSON 审计并打印关键值。"""
    old = VPK(OLD_VPK)
    new = VPK(NEW_VPK)
    old_names = sorted(old.filenames())
    new_names = sorted(new.filenames())
    changed = [n for n in old_names if old[n].read() != new[n].read()]

    import io
    new_vtf = vtf.VTF.read(io.BytesIO((OUT / "city_facade_office_new.vtf").read_bytes()))
    new_preview = new_vtf.get(frame=0, mipmap=0).to_PIL()
    old_vtf = vtf.VTF.read(io.BytesIO((OLD_MAT / "game_city_facade_office.vtf").read_bytes()))
    old_preview = old_vtf.get(frame=0, mipmap=0).to_PIL()

    bsp = ROOT / "maps" / "campaign" / "skyscraper_c3.bsp"
    game_bsp = GAME / "maps" / "skyscraper_c3.bsp"
    vmf = ROOT / "maps" / "campaign" / "skyscraper_c3.vmf"
    log = (GAME / "console.log").read_text(errors="ignore")
    bad = {
        "error_reading_material": log.count("Error reading material"),
        "material_not_found": log.count("Material not found"),
        "no_steam_logon": log.count("No Steam logon"),
        "invalid_vtf_minor": log.count("invalid minor version"),
        "invalid_vtf_header": log.count("invalid full header"),
    }
    result = {
        "round": "R108",
        "map": "skyscraper_c3",
        "material": "city_facade_office",
        "old_texture": {"size": old_preview.size, "mean_rgb": mean_rgb(old_preview)},
        "new_texture": {"size": new_preview.size, "mean_rgb": mean_rgb(new_preview)},
        "new_vtf": {
            "path": str(OUT / "city_facade_office_new.vtf"),
            "bytes": (OUT / "city_facade_office_new.vtf").stat().st_size,
            "sha256": sha(OUT / "city_facade_office_new.vtf"),
            "version": list(new_vtf.version),
            "format": str(new_vtf.format),
            "width": new_vtf.width,
            "height": new_vtf.height,
            "mipmaps": new_vtf.mipmap_count,
        },
        "vmt": {
            "path": str(ROOT / "maps" / "r82_theme_sky_assets" / "materials" / "coord2map" / "city_facade_office.vmt"),
            "bytes": (ROOT / "maps" / "r82_theme_sky_assets" / "materials" / "coord2map" / "city_facade_office.vmt").stat().st_size,
            "sha256": sha(ROOT / "maps" / "r82_theme_sky_assets" / "materials" / "coord2map" / "city_facade_office.vmt"),
        },
        "vpk": {
            "source": {"bytes": NEW_VPK.stat().st_size, "sha256": sha(NEW_VPK), "entries": len(new_names)},
            "game": {"bytes": (GAME / "addons" / "zz_theme_sky.vpk").stat().st_size, "sha256": sha(GAME / "addons" / "zz_theme_sky.vpk")},
            "old_bytes": OLD_VPK.stat().st_size,
            "delta_bytes": NEW_VPK.stat().st_size - OLD_VPK.stat().st_size,
            "same_entry_list": old_names == new_names,
            "changed_entries": changed,
        },
        "bsp": {
            "source_bytes": bsp.stat().st_size, "source_sha256": sha(bsp),
            "game_bytes": game_bsp.stat().st_size, "game_sha256": sha(game_bsp),
            "same": sha(bsp) == sha(game_bsp),
            "unchanged_since_r105": sha(bsp) == "5a9806d700af82bd65d4d622e0509621494296d6c147c1600599bdc60424a8c9",
            "vmf_bytes": vmf.stat().st_size, "vmf_sha256": sha(vmf),
        },
        "console": {"bad_counts": bad, "map_line": "Map: skyscraper_c3" in log},
        "evidence": {
            "texture_compare": str(ROOT / "reports" / "r108_facade_texture_compare.png"),
            "in_game_after": str(ROOT / "reports" / "r108_c3_office_after.png"),
            "in_game_before": str(ROOT / "reports" / "r108_c3_office_before.png"),
        },
    }
    (ROOT / "reports" / "r108_material_audit.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    # 保留一段可复核的控制台关键行
    keep = [ln for ln in log.splitlines() if any(k in ln for k in ("Map: skyscraper_c3", "noclip", "Error reading material", "[r88 urban]"))]
    (ROOT / "reports" / "r108_console_excerpt.txt").write_text("\n".join(keep[-16:]), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
