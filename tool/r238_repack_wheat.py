# -*- coding: utf-8 -*-
"""R238：把 wheat_c1 终版 BSP 与长雨脚本替换进 wheat_campaign.vpk。"""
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
GAME_ROOT = GAME.parent
VPK_EXE = GAME_ROOT / "bin" / "vpk.exe"
PACK = "wheat_campaign.vpk"
BSP = MAPS / "campaign" / "wheat_c1.bsp"
SCRIPT = ROOT / "scripts" / "vscripts" / "r88_weather_wheat_c1.nut"
PRE = Path(r"D:\L4D2_Work\r238_wheat_c1_rain_20261201-023616\wheat_campaign_pre.vpk")
STAGE = Path(r"D:\L4D2_Work\r238_stage_wheat_c1")
OUT = ROOT / "reports" / "r238_wheat_c1_vpk_audit.json"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容摘要前 16 位。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main() -> None:
    """重打 VPK 并校验只变 c1 BSP + 新脚本。"""
    source = MAPS / PACK
    if not PRE.exists():
        raise SystemExit("缺少 pre wheat 包")
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    if packed.exists():
        packed.unlink()

    old = VPK(str(PRE))
    old_names = sorted(old.filenames())
    old_digest = {n: digest(old[n].read()) for n in old_names}
    old.extract_all(str(STAGE))

    dest_bsp = STAGE / "maps" / "wheat_c1.bsp"
    shutil.copy2(BSP, dest_bsp)
    dest_script = STAGE / "scripts" / "vscripts" / "r88_weather_wheat_c1.nut"
    dest_script.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SCRIPT, dest_script)

    subprocess.run([str(VPK_EXE), str(STAGE)], cwd=str(STAGE.parent), check=True,
                   capture_output=True, text=True)
    new = VPK(str(packed))
    new_names = sorted(new.filenames())
    added = sorted(set(new_names) - set(old_names))
    if added != ["scripts/vscripts/r88_weather_wheat_c1.nut"]:
        raise SystemExit(f"新增条目异常 {added}")
    if set(old_names) - set(new_names):
        raise SystemExit("有旧条目丢失")
    changed = [n for n in old_names if digest(new[n].read()) != old_digest[n]]
    if changed != ["maps/wheat_c1.bsp"]:
        raise SystemExit(f"变化条目异常 {changed}")
    if new["maps/wheat_c1.bsp"].read() != BSP.read_bytes():
        raise SystemExit("包内 BSP 不一致")
    if new["scripts/vscripts/r88_weather_wheat_c1.nut"].read() != SCRIPT.read_bytes():
        raise SystemExit("包内脚本不一致")

    shutil.copy2(packed, source)
    shutil.copy2(packed, GAME / "addons" / PACK)
    shutil.copy2(BSP, GAME / "maps" / "wheat_c1.bsp")
    shutil.copy2(SCRIPT, GAME / "scripts" / "vscripts" / SCRIPT.name)

    result = {
        "round": "R238",
        "map": "wheat_c1",
        "bsp": {"bytes": BSP.stat().st_size, "sha256": sha(BSP)},
        "script": {"bytes": SCRIPT.stat().st_size, "sha256": sha(SCRIPT)},
        "pack": {
            "entries_before": len(old_names),
            "entries_after": len(new_names),
            "bytes_before": PRE.stat().st_size,
            "bytes_after": packed.stat().st_size,
            "sha_before": sha(PRE),
            "sha_after": sha(packed),
            "added": added,
            "changed_vs_pre": changed,
        },
        "game_pack_sha256": sha(GAME / "addons" / PACK),
        "game_bsp_sha256": sha(GAME / "maps" / "wheat_c1.bsp"),
        "game_script_sha256": sha(GAME / "scripts" / "vscripts" / SCRIPT.name),
        "all_expected": True,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
