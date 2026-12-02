# -*- coding: utf-8 -*-
"""R135：把 c2 湿路 BSP 与 VMT 打入 wheat 战役包。"""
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
PACK = "wheat_campaign.vpk"
BSP = MAPS / "campaign" / "wheat_c2.bsp"
VMT = MAPS / "r135_vmt" / "wheat_r0ad.vmt"
BACKUP = MAPS / "r135_wheat_c2_wet_road_baseline_20261128-2115"
STAGE = MAPS / "_r135_stage_wet_road"
OUT = ROOT / "reports" / "r135_wheat_c2_final_audit.json"


def sha(path):
    """SHA256 大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data):
    """摘要前 16 位。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main():
    """重打包，只允许 c2 BSP 和湿路 VMT 变化。"""
    source = MAPS / PACK
    game_pack = GAME / "addons" / PACK
    baseline = BACKUP / PACK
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
    shutil.copy2(BSP, STAGE / "maps" / "wheat_c2.bsp")
    (STAGE / "materials" / "coord2map").mkdir(parents=True, exist_ok=True)
    shutil.copy2(VMT, STAGE / "materials" / "coord2map" / "wheat_r0ad.vmt")
    subprocess.run([str(VPK_EXE), str(STAGE)], cwd=str(MAPS), check=True, capture_output=True, text=True)
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    new_pack = VPK(packed)
    new_names = sorted(new_pack.filenames())
    expected_names = sorted(names + ["materials/coord2map/wheat_r0ad.vmt"])
    if new_names != expected_names:
        raise RuntimeError("条目列表不符合预期")
    changed = [n for n in new_names if old_digest.get(n) != digest(new_pack[n].read())]
    if changed != ["maps/wheat_c2.bsp", "materials/coord2map/wheat_r0ad.vmt"]:
        raise RuntimeError(f"变化条目异常 {changed}")
    if digest(new_pack["maps/wheat_c2.bsp"].read()) != digest(BSP.read_bytes()):
        raise RuntimeError("包内 BSP 不一致")

    baseline_pack = VPK(baseline)
    base_digest = {n: digest(baseline_pack[n].read()) for n in sorted(baseline_pack.filenames())}
    changed_vs_base = [n for n in new_names if base_digest.get(n) != digest(new_pack[n].read())]
    if changed_vs_base != ["maps/wheat_c2.bsp", "materials/coord2map/wheat_r0ad.vmt"]:
        raise RuntimeError(f"相对基线变化异常 {changed_vs_base}")

    shutil.copy2(packed, source)
    shutil.copy2(packed, game_pack)
    shutil.copy2(BSP, GAME / "maps" / "wheat_c2.bsp")
    result = {
        "round": "R135",
        "map": "wheat_c2",
        "bsp": {"bytes": BSP.stat().st_size, "sha256": sha(BSP)},
        "vmt": {"bytes": VMT.stat().st_size, "sha256": sha(VMT)},
        "pack": {
            "entries": len(new_names),
            "bytes_before": bytes_before,
            "bytes_after": packed.stat().st_size,
            "sha_before": sha_before,
            "sha_after": sha(packed),
            "changed_vs_current": changed,
            "changed_vs_baseline": changed_vs_base,
            "baseline_sha256": sha(baseline),
        },
        "game_pack_sha256": sha(game_pack),
        "all_expected": changed == ["maps/wheat_c2.bsp", "materials/coord2map/wheat_r0ad.vmt"],
        "all_game_match": sha(game_pack) == sha(packed),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
