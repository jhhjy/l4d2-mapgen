# -*- coding: utf-8 -*-
"""R109：把三套战役包内的 city_facade_office 旧占位材质同步为 R108 新窗格。

背景：R108 只重打了按字母序最后加载的 zz_theme_sky.vpk；island/wheat/maze
三个战役包里仍带 174,992 B 的近黑旧 VTF，加载顺序变化时可能回覆盖新图。
本轮只替换每个包里的 .vmt/.vtf 两条，其余条目逐条校验后原样保留。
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
MAT_SRC = GAME / "materials" / "coord2map"
PACKS = ["island_campaign.vpk", "wheat_campaign.vpk", "maze_campaign.vpk"]
EXPECTED = {
    "materials/coord2map/city_facade_office.vmt",
    "materials/coord2map/city_facade_office.vtf",
}


def sha256(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(data: bytes) -> str:
    """内容短哈希，用于逐条比对。"""
    return hashlib.sha256(data).hexdigest()[:16]


def repack_one(name: str, backup: Path) -> dict:
    """重打单包，返回审计数据；任何异常保留 staging 供排查。"""
    source = MAPS / name
    game_pack = GAME / "addons" / name
    if not source.exists() or not game_pack.exists():
        raise FileNotFoundError(f"缺少包：{source} 或 {game_pack}")
    stage = MAPS / f"_r109_stage_{name.replace('.vpk', '')}"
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
    shutil.copy2(MAT_SRC / "city_facade_office.vmt", dst / "city_facade_office.vmt")
    shutil.copy2(MAT_SRC / "city_facade_office.vtf", dst / "city_facade_office.vtf")
    print(f"{name}: 已替换 .vmt/.vtf")

    p = subprocess.run([str(VPK_EXE), "."], cwd=str(stage), capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"vpk {name} 失败: {p.stdout[-1200:]} {p.stderr[-1200:]}")
    packed = stage / "..vpk"
    if not packed.exists():
        packed = MAPS / f"_r109_stage_{name.replace('.vpk', '')}.vpk"
    if not packed.exists():
        raise RuntimeError(f"{name}: 找不到重打产物")

    new_pack = VPK(packed)
    new_names = sorted(new_pack.filenames())
    if new_names != old_names:
        raise RuntimeError(f"{name}: 条目列表变化 {len(old_names)} -> {len(new_names)}")
    changed = []
    for n in old_names:
        if digest(new_pack[n].read()) != old_entries[n]:
            changed.append(n)
    if set(changed) != EXPECTED:
        raise RuntimeError(f"{name}: 变化条目异常 {changed}")

    # 先备份旧包，再写回源与游戏目录；两者使用同一份新包保证一致。
    old_source_sha = sha256(source)
    old_game_sha = sha256(game_pack)
    if (backup / f"source_{name}").exists():
        assert sha256(backup / f"source_{name}") == old_source_sha
    if (backup / f"game_{name}").exists():
        assert sha256(backup / f"game_{name}") == old_game_sha
    shutil.copy2(packed, source)
    shutil.copy2(packed, game_pack)
    new_sha = sha256(source)
    assert sha256(game_pack) == new_sha

    result = {
        "pack": name,
        "old_bytes": len((backup / f"source_{name}").read_bytes()),
        "new_bytes": source.stat().st_size,
        "delta_bytes": source.stat().st_size - (backup / f"source_{name}").stat().st_size,
        "old_sha256": old_source_sha,
        "new_sha256": new_sha,
        "game_sha256": sha256(game_pack),
        "entries": len(new_names),
        "changed_entries": changed,
        "new_vmt": {"bytes": (dst / "city_facade_office.vmt").stat().st_size,
                    "sha256": sha256(dst / "city_facade_office.vmt")},
        "new_vtf": {"bytes": (dst / "city_facade_office.vtf").stat().st_size,
                    "sha256": sha256(dst / "city_facade_office.vtf")},
        "old_normal_unchanged": digest(new_pack["materials/coord2map/city_facade_office_n.vtf"].read())
        == old_entries["materials/coord2map/city_facade_office_n.vtf"],
    }
    print(f"{name}: {result['old_bytes']} -> {result['new_bytes']} B, changed={changed}")
    return result


def main() -> None:
    """对三个包逐个重打并写审计 JSON。"""
    backup = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if backup is None or not backup.exists():
        raise SystemExit("需要传入存在的备份目录")
    results = [repack_one(name, backup) for name in PACKS]
    out = ROOT / "reports" / "r109_facade_sync_audit.json"
    out.write_text(json.dumps({
        "round": "R109",
        "target_map": "skyscraper_c2",
        "change": "sync city_facade_office vmt/vtf into island/wheat/maze campaign VPKs",
        "backup_dir": str(backup),
        "material_source": str(MAT_SRC),
        "material_hashes": {
            "vmt": sha256(MAT_SRC / "city_facade_office.vmt"),
            "vtf": sha256(MAT_SRC / "city_facade_office.vtf"),
            "normal": sha256(MAT_SRC / "city_facade_office_n.vtf"),
        },
        "packs": results,
        "all_expected": all(set(x["changed_entries"]) == EXPECTED for x in results),
        "all_game_match": all(x["new_sha256"] == x["game_sha256"] for x in results),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"AUDIT={out}")


if __name__ == "__main__":
    main()
