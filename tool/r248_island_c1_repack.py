# -*- coding: utf-8 -*-
"""R248：把湿沙版 island_c1.bsp 重打进 island_campaign.vpk。

只允许 maps/island_c1.bsp 变化；包内 island_damp.vmt 与 c2/c3 BSP 保持原字节。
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
BACKUP = Path(r"D:\L4D2_Work\r248_island_c1_wetsand_20261201-104622")
STAGE = Path(r"D:\L4D2_Work\r248_stage_island_c1")
OUT = ROOT / "reports" / "r248_island_c1_vpk_audit.json"
EXPECT_OLD_PACK_SHA = "A2773F09940ACE235020E2095F83A47C6B0757DDB2991F0B3BE1393901C62FA1"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容摘要前 16 位。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main() -> int:
    """重打包并验证只改 maps/island_c1.bsp。"""
    source = MAPS / PACK
    game_pack = GAME / "addons" / PACK
    if not source.exists():
        raise SystemExit("缺少 island_campaign.vpk")
    if sha(source) != EXPECT_OLD_PACK_SHA:
        raise SystemExit("当前包不是 R246 终版，拒绝重打")
    bytes_before = source.stat().st_size
    sha_before = sha(source)
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)

    current = VPK(str(source))
    names = sorted(current.filenames())
    old_digest = {n: digest(current[n].read()) for n in names}
    if "maps/island_c1.bsp" not in names:
        raise SystemExit("包内没有 island_c1.bsp")
    if "materials/coord2map/island_damp.vmt" not in names:
        raise SystemExit("包内没有 island_damp.vmt")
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
    if digest(new_pack["materials/coord2map/island_damp.vmt"].read()) != old_digest[
        "materials/coord2map/island_damp.vmt"
    ]:
        raise RuntimeError("island_damp.vmt 被意外改动")

    shutil.copy2(packed, source)
    shutil.copy2(packed, game_pack)
    shutil.copy2(BSP, GAME / "maps" / "island_c1.bsp")
    audit = {
        "round": "R248",
        "map": "island_c1",
        "bsp": {"bytes": BSP.stat().st_size, "sha256": sha(BSP)},
        "pack": {
            "entries": len(names),
            "bytes_before": bytes_before,
            "bytes_after": packed.stat().st_size,
            "sha_before": sha_before,
            "sha_after": sha(packed),
            "changed_vs_current": changed,
            "original_sha256": sha(BACKUP / "island_campaign_pre.vpk"),
        },
        "material": {
            "island_damp_present": True,
            "island_damp_unchanged": True,
        },
        "game_pack_sha256": sha(game_pack),
        "all_expected": changed == ["maps/island_c1.bsp"],
        "all_game_match": sha(game_pack) == sha(packed),
    }
    audit["pass"] = audit["all_expected"] and audit["all_game_match"]
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if audit["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
