# -*- coding: utf-8 -*-
"""R111：把湿麦茬 albedo/normal 同步进四个活跃 VPK 和游戏 loose。
只替换两张 VTF，VMT 保持原哈希；其余条目逐条核对，异常不写回。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")
MAT_SRC = MAPS / "r111_wheat_stubble_assets" / "materials" / "coord2map"
CANON = MAPS / "r82_theme_sky_assets" / "materials" / "coord2map"
PACKS = ["island_campaign.vpk", "wheat_campaign.vpk", "maze_campaign.vpk", "zz_theme_sky.vpk"]
EXPECTED = {
    "materials/coord2map/wheat_stubble.vtf",
    "materials/coord2map/wheat_stubble_n.vtf",
}


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(data: bytes) -> str:
    """内容短哈希，用于逐条比对。"""
    return hashlib.sha256(data).hexdigest()[:16]


def repack_one(name: str, backup: Path) -> dict:
    """重打单包并校验；失败不写回，保留 staging。"""
    source = MAPS / name
    game_pack = GAME / "addons" / name
    if not source.exists() or not game_pack.exists():
        raise FileNotFoundError(f"缺少包：{source} 或 {game_pack}")
    stage = MAPS / f"_r111_stage_{name.replace('.vpk', '')}"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)

    pack = VPK(source)
    old_names = sorted(pack.filenames())
    old_entries = {n: digest(pack[n].read()) for n in old_names}
    pack.extract_all(str(stage))
    print(f"{name}: 解包 {len(old_names)} 条")

    dst = stage / "materials" / "coord2map"
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(MAT_SRC / "wheat_stubble.vtf", dst / "wheat_stubble.vtf")
    shutil.copy2(MAT_SRC / "wheat_stubble_n.vtf", dst / "wheat_stubble_n.vtf")
    print(f"{name}: 已替换 albedo + normal，VMT 不动")

    p = subprocess.run([str(VPK_EXE), str(stage)], cwd=str(MAPS), capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"vpk {name} 失败: {p.stdout[-1200:]} {p.stderr[-1200:]}")
    packed = stage.parent / f"{stage.name}.vpk"
    if not packed.exists():
        raise RuntimeError(f"{name}: 找不到重打产物 {packed}")

    new_pack = VPK(packed)
    new_names = sorted(new_pack.filenames())
    if new_names != old_names:
        raise RuntimeError(f"{name}: 条目列表变化 {len(old_names)} -> {len(new_names)}")
    changed = [n for n in old_names if digest(new_pack[n].read()) != old_entries[n]]
    if set(changed) != EXPECTED:
        raise RuntimeError(f"{name}: 变化条目异常 {changed}")
    if digest(new_pack["materials/coord2map/wheat_stubble.vmt"].read()) != old_entries[
        "materials/coord2map/wheat_stubble.vmt"
    ]:
        raise RuntimeError(f"{name}: VMT 被意外改动")
    new_sha = sha(packed)
    if not (backup / f"source_{name}").exists() or not (backup / f"game_{name}").exists():
        raise FileNotFoundError(f"{name}: 备份不完整")
    # 写回前再次核对旧包与备份一致，避免覆盖未知版本。
    if sha(source) != sha(backup / f"source_{name}") or sha(game_pack) != sha(backup / f"game_{name}"):
        raise RuntimeError(f"{name}: 当前包与备份哈希不一致，停止写回")

    shutil.copy2(packed, source)
    shutil.copy2(packed, game_pack)
    if sha(source) != sha(game_pack):
        raise RuntimeError(f"{name}: 源包与游戏 addons 哈希不一致")

    result = {
        "pack": name,
        "old_bytes": (backup / f"source_{name}").stat().st_size,
        "new_bytes": source.stat().st_size,
        "delta_bytes": source.stat().st_size - (backup / f"source_{name}").stat().st_size,
        "old_sha256": sha(backup / f"source_{name}"),
        "new_sha256": sha(source),
        "game_sha256": sha(game_pack),
        "entries": len(new_names),
        "changed_entries": changed,
        "vmt_unchanged": True,
        "new_vtf": {"bytes": (dst / "wheat_stubble.vtf").stat().st_size,
                    "sha256": sha(dst / "wheat_stubble.vtf")},
        "new_normal": {"bytes": (dst / "wheat_stubble_n.vtf").stat().st_size,
                       "sha256": sha(dst / "wheat_stubble_n.vtf")},
    }
    print(f"{name}: {result['old_bytes']} -> {result['new_bytes']} B, changed={changed}")
    return result


def main() -> None:
    """按备份目录执行四包同步，并写审计 JSON。"""
    if len(sys.argv) < 2:
        raise SystemExit("需要传入备份目录")
    backup = Path(sys.argv[1])
    if not backup.exists():
        raise SystemExit(f"备份目录不存在：{backup}")
    results = [repack_one(name, backup) for name in PACKS]

    # 新材质同时放进游戏 loose 与工程 canonical 源目录，避免只依赖加载顺序。
    for target in (GAME / "materials" / "coord2map", CANON):
        target.mkdir(parents=True, exist_ok=True)
        for fn in ["wheat_stubble.vtf", "wheat_stubble_n.vtf"]:
            shutil.copy2(MAT_SRC / fn, target / fn)

    loose = {
        "vtf": {"bytes": (GAME / "materials/coord2map/wheat_stubble.vtf").stat().st_size,
                "sha256": sha(GAME / "materials/coord2map/wheat_stubble.vtf")},
        "normal": {"bytes": (GAME / "materials/coord2map/wheat_stubble_n.vtf").stat().st_size,
                   "sha256": sha(GAME / "materials/coord2map/wheat_stubble_n.vtf")},
        "vmt_sha256": sha(GAME / "materials/coord2map/wheat_stubble.vmt"),
    }
    out = ROOT / "reports" / "r111_wheat_stubble_sync_audit.json"
    result = {
        "round": "R111",
        "target_map": "wheat_c1",
        "change": "replace shared wheat_stubble albedo/normal in four VPKs and game loose",
        "backup_dir": str(backup),
        "source_assets": str(MAT_SRC),
        "asset_hashes": {
            "vtf": sha(MAT_SRC / "wheat_stubble.vtf"),
            "normal": sha(MAT_SRC / "wheat_stubble_n.vtf"),
            "vmt": sha(MAT_SRC / "wheat_stubble.vmt"),
        },
        "packs": results,
        "all_expected": all(set(x["changed_entries"]) == EXPECTED for x in results),
        "all_game_match": all(x["new_sha256"] == x["game_sha256"] for x in results),
        "loose": loose,
    }
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"AUDIT={out}")


if __name__ == "__main__":
    main()
