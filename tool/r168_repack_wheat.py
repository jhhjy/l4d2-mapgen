# -*- coding: utf-8 -*-
"""R168：把移位的 wheat_c2.bsp 替换进 wheat_campaign.vpk，并同步游戏副本。

只改变 VPK 中的 maps/wheat_c2.bsp 一个条目；源包、游戏 addons、包内 BSP、
游戏 loose BSP 最终必须同哈希。staging 放在 D 盘，结束后由外部清理。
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
PACK = "wheat_campaign.vpk"
BSP = MAPS / "campaign" / "wheat_c2.bsp"
BACKUP = Path(r"D:\L4D2_Work\r168_wheat_c2_fence_shoulder_20261129-1205")
STAGE = Path(r"D:\L4D2_Work\r168_stage_wheat_c2")
OUT = ROOT / "reports" / "r168_wheat_c2_vpk_audit.json"


def sha(path: Path) -> str:
    """文件 SHA256，统一大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容摘要前 16 位。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main() -> None:
    """重打包并验证只改 maps/wheat_c2.bsp。"""
    source = MAPS / PACK
    game_pack = GAME / "addons" / PACK
    original = BACKUP / "wheat_campaign.vpk"
    if not original.exists():
        raise SystemExit("缺少 R168 修改前 VPK 备份")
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
    shutil.copy2(BSP, STAGE / "maps" / "wheat_c2.bsp")
    subprocess.run([str(VPK_EXE), str(STAGE)], cwd=str(STAGE.parent), check=True, capture_output=True, text=True)
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    new_pack = VPK(str(packed))
    if sorted(new_pack.filenames()) != names:
        raise RuntimeError("条目列表变化")
    changed = [n for n in names if digest(new_pack[n].read()) != old_digest[n]]
    if changed != ["maps/wheat_c2.bsp"]:
        raise RuntimeError(f"变化条目异常 {changed}")
    if digest(new_pack["maps/wheat_c2.bsp"].read()) != digest(BSP.read_bytes()):
        raise RuntimeError("包内 BSP 不一致")

    orig = VPK(str(original))
    orig_digest = {n: digest(orig[n].read()) for n in sorted(orig.filenames())}
    final = VPK(str(packed))
    changed_vs_orig = [n for n in sorted(final.filenames()) if orig_digest.get(n) != digest(final[n].read())]
    if changed_vs_orig != ["maps/wheat_c2.bsp"]:
        raise RuntimeError(f"相对原包变化异常 {changed_vs_orig}")

    shutil.copy2(packed, source)
    shutil.copy2(packed, game_pack)
    shutil.copy2(BSP, GAME / "maps" / "wheat_c2.bsp")
    result = {
        "round": "R168",
        "map": "wheat_c2",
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
        "game_loose_sha256": sha(GAME / "maps" / "wheat_c2.bsp"),
        "all_expected": changed == ["maps/wheat_c2.bsp"] and changed_vs_orig == ["maps/wheat_c2.bsp"],
        "all_game_match": sha(game_pack) == sha(packed) and sha(GAME / "maps" / "wheat_c2.bsp") == sha(BSP),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
