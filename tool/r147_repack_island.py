# -*- coding: utf-8 -*-
"""R147：把带救生圈的 island_c2 BSP 重打进 island_campaign.vpk。

只允许 maps/island_c2.bsp 变化；其余 190 条保持原内容。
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
BSP = MAPS / "campaign" / "island_c2.bsp"
PACK = MAPS / "island_campaign.vpk"
GAME_PACK = GAME / "addons" / "island_campaign.vpk"
GAME_BSP = GAME / "maps" / "island_c2.bsp"
BACKUP_DIR = MAPS / "r147_island_c2_lifering_20261129-0356"
BACKUP = BACKUP_DIR / "island_campaign.vpk"
STAGE = MAPS / "_r147_stage_island"
OUT = ROOT / "reports" / "r147_island_c2_vpk_audit.json"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容摘要前 16 位。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main() -> None:
    """重打并校验源包、游戏包、包内 BSP。"""
    if not BACKUP.exists():
        raise SystemExit(f"缺少备份包: {BACKUP}")
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    current = VPK(str(PACK))
    names = sorted(current.filenames())
    old_digest = {n: digest(current[n].read()) for n in names}
    current.extract_all(str(STAGE))
    # 包内条目是 maps/island_c2.bsp；源文件在 maps/campaign/。
    target = STAGE / "maps" / "island_c2.bsp"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BSP, target)
    proc = subprocess.run([str(VPK_EXE), str(STAGE)], cwd=str(MAPS), capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"vpk 失败: {proc.stdout[-1200:]} {proc.stderr[-1200:]}")
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    new_pack = VPK(str(packed))
    if sorted(new_pack.filenames()) != names:
        raise RuntimeError("VPK 条目数量/名称变化")
    changed_now = [n for n in names if digest(new_pack[n].read()) != old_digest[n]]
    if changed_now != ["maps/island_c2.bsp"]:
        raise RuntimeError(f"相对当前包变化异常: {changed_now}")
    if digest(new_pack["maps/island_c2.bsp"].read()) != digest(BSP.read_bytes()):
        raise RuntimeError("包内 BSP 与源不一致")

    orig = VPK(str(BACKUP))
    orig_digest = {n: digest(orig[n].read()) for n in sorted(orig.filenames())}
    final = VPK(str(packed))
    changed_orig = [n for n in sorted(final.filenames()) if orig_digest.get(n) != digest(final[n].read())]
    if changed_orig != ["maps/island_c2.bsp"]:
        raise RuntimeError(f"相对备份包变化异常: {changed_orig}")

    shutil.copy2(packed, PACK)
    shutil.copy2(packed, GAME_PACK)
    shutil.copy2(BSP, GAME_BSP)
    audit = {
        "round": "R147",
        "map": "island_c2",
        "bsp": {"bytes": BSP.stat().st_size, "sha256": sha(BSP)},
        "pack": {
            "entries": len(names),
            "bytes_before": BACKUP.stat().st_size,
            "bytes_after": PACK.stat().st_size,
            "sha_before": sha(BACKUP),
            "sha_after": sha(PACK),
            "changed_vs_current": changed_now,
            "changed_vs_original": changed_orig,
        },
        "game_pack_sha256": sha(GAME_PACK),
        "game_bsp_sha256": sha(GAME_BSP),
        "all_expected": changed_now == ["maps/island_c2.bsp"] and changed_orig == ["maps/island_c2.bsp"],
        "all_game_match": sha(PACK) == sha(GAME_PACK) and sha(BSP) == sha(GAME_BSP),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
