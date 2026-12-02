# -*- coding: utf-8 -*-
"""R159：把 maze_alone.bsp 替换进 maze_campaign.vpk，并校验只变这一条目。"""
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
PACK = "maze_campaign.vpk"
BSP = MAPS / "maze_alone.bsp"
BACKUP = MAPS / "r159_maze_alone_mopbucket_20261129-0745"
STAGE = Path(r"D:\L4D2_Work\r159_stage_maze_alone")
OUT = ROOT / "reports" / "r159_maze_alone_vpk_audit.json"


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容摘要前 16 位。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main() -> None:
    """重打包并验证只改 maps/maze_alone.bsp。"""
    source = MAPS / PACK
    game_pack = GAME / "addons" / PACK
    original = BACKUP / PACK
    if not original.exists():
        raise SystemExit("缺少 R159 原始 VPK 备份")
    if sha(source) != sha(game_pack):
        raise SystemExit("当前源包/游戏包不一致")
    bytes_before = source.stat().st_size
    sha_before = sha(source)
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)

    current = VPK(str(source))
    names = sorted(current.filenames())
    old_digest = {n: digest(current[n].read()) for n in names}
    current.extract_all(str(STAGE))
    shutil.copy2(BSP, STAGE / "maps" / "maze_alone.bsp")
    subprocess.run([str(VPK_EXE), str(STAGE)], cwd=str(STAGE.parent), check=True, capture_output=True, text=True)
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    new_pack = VPK(str(packed))
    if sorted(new_pack.filenames()) != names:
        raise RuntimeError("条目列表变化")
    changed = [n for n in names if digest(new_pack[n].read()) != old_digest[n]]
    if changed != ["maps/maze_alone.bsp"]:
        raise RuntimeError(f"变化条目异常 {changed}")
    if digest(new_pack["maps/maze_alone.bsp"].read()) != digest(BSP.read_bytes()):
        raise RuntimeError("包内 BSP 不一致")

    orig = VPK(str(original))
    orig_digest = {n: digest(orig[n].read()) for n in sorted(orig.filenames())}
    final = VPK(str(packed))
    changed_vs_orig = [n for n in sorted(final.filenames()) if orig_digest.get(n) != digest(final[n].read())]
    if changed_vs_orig != ["maps/maze_alone.bsp"]:
        raise RuntimeError(f"相对原包变化异常 {changed_vs_orig}")

    shutil.copy2(packed, source)
    shutil.copy2(packed, game_pack)
    shutil.copy2(BSP, GAME / "maps" / "maze_alone.bsp")
    result = {
        "round": "R159",
        "map": "maze_alone",
        "bsp": {"bytes": BSP.stat().st_size, "sha256": sha(BSP)},
        "pack": {
            "entries": len(names),
            "bytes_before": bytes_before,
            "bytes_after": packed.stat().st_size,
            "sha_before": sha_before,
            "sha_after": sha(packed),
            "changed_vs_current": changed,
            "changed_vs_original": changed_vs_orig,
            "original_sha256": sha(original),
        },
        "game_pack_sha256": sha(game_pack),
        "all_expected": changed == ["maps/maze_alone.bsp"] and changed_vs_orig == ["maps/maze_alone.bsp"],
        "all_game_match": sha(game_pack) == sha(packed),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
