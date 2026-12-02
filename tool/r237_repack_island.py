# -*- coding: utf-8 -*-
"""R237：把 island_c3.bsp 替换进 island_campaign.vpk，只变 maps/island_c3.bsp。"""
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
BSP = MAPS / "campaign" / "island_c3.bsp"
BASELINE = Path(r"D:\L4D2_Work\r237_island_c3_sea_20261201-021630") / PACK
STAGE = Path(r"D:\L4D2_Work\r236_stage_island_c3")
OUT = ROOT / "reports" / "r237_island_c3_vpk_audit.json"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容摘要前 16 位。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main() -> None:
    """重打包并验证只改 maps/island_c3.bsp。"""
    source = MAPS / PACK
    game_pack = GAME / "addons" / PACK
    if not source.exists():
        raise SystemExit("缺少当前 island_campaign.vpk")
    # 当前包已包含 R237 环岛海版本，不再要求等于原始基线。
    bytes_before = source.stat().st_size
    sha_before = sha(source)
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)

    current = VPK(str(source))
    names = sorted(current.filenames())
    old_digest = {n: digest(current[n].read()) for n in names}
    current.extract_all(str(STAGE))
    shutil.copy2(BSP, STAGE / "maps" / "island_c3.bsp")
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    if packed.exists():
        packed.unlink()
    subprocess.run(
        [str(VPK_EXE), str(STAGE)],
        cwd=str(STAGE.parent),
        check=True,
        capture_output=True,
        text=True,
    )
    new_pack = VPK(str(packed))
    if sorted(new_pack.filenames()) != names:
        raise RuntimeError("条目列表变化")
    changed = [n for n in names if digest(new_pack[n].read()) != old_digest[n]]
    if changed != ["maps/island_c3.bsp"]:
        raise RuntimeError(f"变化条目异常 {changed}")
    if digest(new_pack["maps/island_c3.bsp"].read()) != digest(BSP.read_bytes()):
        raise RuntimeError("包内 BSP 不一致")

    shutil.copy2(packed, source)
    shutil.copy2(packed, game_pack)
    shutil.copy2(BSP, GAME / "maps" / "island_c3.bsp")
    result = {
        "round": "R237",
        "map": "island_c3",
        "bsp": {"bytes": BSP.stat().st_size, "sha256": sha(BSP)},
        "pack": {
            "entries": len(names),
            "bytes_before": bytes_before,
            "bytes_after": packed.stat().st_size,
            "sha_before": sha_before,
            "sha_after": sha(packed),
            "changed_vs_current": changed,
            "original_sha256": sha(BASELINE),
        },
        "game_pack_sha256": sha(game_pack),
        "all_expected": changed == ["maps/island_c3.bsp"],
        "all_game_match": sha(game_pack) == sha(packed),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()



