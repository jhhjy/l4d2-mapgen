# -*- coding: utf-8 -*-
"""R137：把 island_c1 候选 BSP 与湿甲板 VMT 重打进 island_campaign.vpk。

源包为当前 191 条正式包；只允许新增 materials/coord2map/island_deck.vmt
并替换 maps/island_c1.bsp。用 vpk.exe 重打，避免手写 1.6 版目录出错。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")
PACK = "island_campaign.vpk"
BSP = MAPS / "campaign" / "island_c1.bsp"
VMT = MAPS / "r137_vmt" / "island_deck.vmt"
BACKUP = MAPS / "r137_island_c1_wet_deck_baseline_20261128-2154"
STAGE = MAPS / "_r137_stage_island_campaign"
OUT = ROOT / "reports" / "r137_island_c1_vpk_audit.json"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容摘要前 16 位，便于逐条比较。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main() -> None:
    """保持 191 条旧条目，新增 1 条 VMT，只替换 c1 BSP。"""
    source = MAPS / PACK
    game_pack = GAME / "addons" / PACK
    original = BACKUP / PACK
    if sha(source) != sha(game_pack):
        raise SystemExit("当前源包与游戏包不一致")
    bytes_before = source.stat().st_size
    sha_before = sha(source)
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)

    current = VPK(source)
    names = sorted(current.filenames())
    old_digest = {n: digest(current[n].read()) for n in names}
    current.extract_all(str(STAGE))
    shutil.copy2(BSP, STAGE / "maps" / "island_c1.bsp")
    target_vmt = STAGE / "materials" / "coord2map" / "island_deck.vmt"
    target_vmt.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(VMT, target_vmt)

    subprocess.run([str(VPK_EXE), str(STAGE)], cwd=str(MAPS), check=True, capture_output=True, text=True)
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    new_pack = VPK(packed)
    new_names = sorted(new_pack.filenames())
    expected_new = sorted(names + ["materials/coord2map/island_deck.vmt"])
    if new_names != expected_new:
        raise RuntimeError("条目列表变化异常")
    changed = [n for n in names if digest(new_pack[n].read()) != old_digest[n]]
    if changed != ["maps/island_c1.bsp"]:
        raise RuntimeError(f"旧条目变化异常 {changed}")
    if digest(new_pack["maps/island_c1.bsp"].read()) != digest(BSP.read_bytes()):
        raise RuntimeError("包内 BSP 不一致")
    if digest(new_pack["materials/coord2map/island_deck.vmt"].read()) != digest(VMT.read_bytes()):
        raise RuntimeError("包内 VMT 不一致")

    orig = VPK(original)
    orig_digest = {n: digest(orig[n].read()) for n in sorted(orig.filenames())}
    final = VPK(packed)
    changed_vs_orig = [n for n in sorted(final.filenames()) if orig_digest.get(n) != digest(final[n].read())]
    expected_orig = ["maps/island_c1.bsp", "materials/coord2map/island_deck.vmt"]
    if changed_vs_orig != expected_orig:
        raise RuntimeError(f"相对原包变化异常 {changed_vs_orig}")

    shutil.copy2(packed, source)
    shutil.copy2(packed, game_pack)
    shutil.copy2(BSP, GAME / "maps" / "island_c1.bsp")
    result = {
        "round": "R137",
        "map": "island_c1",
        "bsp": {"bytes": BSP.stat().st_size, "sha256": sha(BSP)},
        "pack": {
            "entries_before": len(names),
            "entries_after": len(new_names),
            "bytes_before": bytes_before,
            "bytes_after": packed.stat().st_size,
            "sha_before": sha_before,
            "sha_after": sha(packed),
            "changed_old_entries": changed,
            "changed_vs_original": changed_vs_orig,
            "original_sha256": sha(original),
        },
        "game_pack_sha256": sha(game_pack),
        "all_expected": changed == ["maps/island_c1.bsp"] and changed_vs_orig == expected_orig,
        "all_game_match": sha(game_pack) == sha(packed),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
