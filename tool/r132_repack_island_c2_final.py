# -*- coding: utf-8 -*-
"""R132 final：把 wet wood BSP + 新 VMT 一起装进 island_campaign.vpk。"""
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
BSP = MAPS / "campaign" / "island_c2.bsp"
VMT = MAPS / "r132_vmt" / "island_w00d.vmt"
BACKUP = MAPS / "r132_island_c2_supplies_backup_20261128-2003"
STAGE = MAPS / "_r132_stage_island_campaign_final"
OUT = ROOT / "reports" / "r132_island_c2_vpk_final_audit.json"
EXPECTED_CURRENT = ["materials/coord2map/island_w00d.vmt"]
EXPECTED_ORIG = ["maps/island_c2.bsp", "materials/coord2map/island_w00d.vmt"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data):
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main():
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
    shutil.copy2(BSP, STAGE / "maps" / "island_c2.bsp")
    dest = STAGE / "materials" / "coord2map" / "island_w00d.vmt"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(VMT, dest)
    subprocess.run([str(VPK_EXE), str(STAGE)], cwd=str(MAPS), check=True, capture_output=True, text=True)
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    new_pack = VPK(packed)
    new_names = sorted(new_pack.filenames())
    changed = [n for n in new_names if old_digest.get(n) != digest(new_pack[n].read())]
    if changed != EXPECTED_CURRENT:
        raise RuntimeError(f"变化条目异常 {changed}")

    orig = VPK(original)
    orig_digest = {n: digest(orig[n].read()) for n in sorted(orig.filenames())}
    final = VPK(packed)
    changed_vs_orig = [n for n in sorted(final.filenames()) if orig_digest.get(n) != digest(final[n].read())]
    if changed_vs_orig != EXPECTED_ORIG:
        raise RuntimeError(f"相对原包变化异常 {changed_vs_orig}")
    if digest(final["maps/island_c2.bsp"].read()) != digest(BSP.read_bytes()):
        raise RuntimeError("包内 BSP 不一致")
    if final["materials/coord2map/island_w00d.vmt"].read() != VMT.read_bytes():
        raise RuntimeError("包内 VMT 不一致")

    shutil.copy2(packed, source)
    shutil.copy2(packed, game_pack)
    shutil.copy2(BSP, GAME / "maps" / "island_c2.bsp")
    result = {
        "round": "R132",
        "map": "island_c2",
        "bsp": {"bytes": BSP.stat().st_size, "sha256": sha(BSP)},
        "vmt": {"bytes": VMT.stat().st_size, "sha256": sha(VMT)},
        "pack": {
            "entries_before": len(names),
            "entries_after": len(new_names),
            "bytes_before": bytes_before,
            "bytes_after": packed.stat().st_size,
            "sha_before": sha_before,
            "sha_after": sha(packed),
            "changed_vs_current": changed,
            "changed_vs_original": changed_vs_orig,
            "original_sha256": sha(original),
        },
        "game_pack_sha256": sha(game_pack),
        "all_expected": changed == EXPECTED_CURRENT and changed_vs_orig == EXPECTED_ORIG,
        "all_game_match": sha(game_pack) == sha(packed),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

