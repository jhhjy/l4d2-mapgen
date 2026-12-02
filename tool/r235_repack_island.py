# -*- coding: utf-8 -*-
"""R235：把 island_c1.bsp 替换进 island_campaign.vpk，只变 maps/island_c1.bsp。"""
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
BASELINE = Path(r"D:\L4D2_Work\r235_island_c1_nodrawshelf_20261201-003417") / PACK
STAGE = Path(r"D:\L4D2_Work\r235_stage_island_c1")
OUT = ROOT / "reports" / "r235_island_c1_vpk_audit.json"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容摘要前 16 位。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main() -> None:
    """重打包并验证只改 maps/island_c1.bsp。"""
    source = MAPS / PACK
    game_pack = GAME / "addons" / PACK
    if not BASELINE.exists():
        raise SystemExit("缺少 R235 基线 VPK")
    if sha(source) != sha(BASELINE):
        raise SystemExit("当前源包与 R235 基线不一致")
    bytes_before = source.stat().st_size
    sha_before = sha(source)
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)

    current = VPK(str(source))
    names = sorted(current.filenames())
    old_digest = {n: digest(current[n].read()) for n in names}
    current.extract_all(str(STAGE))
    shutil.copy2(BSP, STAGE / "maps" / "island_c1.bsp")
    subprocess.run(
        [str(VPK_EXE), str(STAGE)],
        cwd=str(STAGE.parent),
        check=True,
        capture_output=True,
        text=True,
    )
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    new_pack = VPK(str(packed))
    if sorted(new_pack.filenames()) != names:
        raise RuntimeError("条目列表变化")
    changed = [n for n in names if digest(new_pack[n].read()) != old_digest[n]]
    if changed != ["maps/island_c1.bsp"]:
        raise RuntimeError(f"变化条目异常 {changed}")
    if digest(new_pack["maps/island_c1.bsp"].read()) != digest(BSP.read_bytes()):
        raise RuntimeError("包内 BSP 不一致")

    shutil.copy2(packed, source)
    shutil.copy2(packed, game_pack)
    shutil.copy2(BSP, GAME / "maps" / "island_c1.bsp")
    result = {
        "round": "R235",
        "map": "island_c1",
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
        "all_expected": changed == ["maps/island_c1.bsp"],
        "all_game_match": sha(game_pack) == sha(packed),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
