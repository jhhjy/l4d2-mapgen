# -*- coding: utf-8 -*-
"""R232：把指定 island_c2.bsp 换进 island_campaign.vpk（用于 A/B 对照）。

用法：python tool\r232_swap_pack.py <bsp路径>
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PACK = ROOT / "maps" / "island_campaign.vpk"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VPK_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")
STAGE = Path(r"D:\L4D2_Work\r232_swap_stage")


def sha(path: Path) -> str:
    """SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """换包。"""
    bsp = Path(sys.argv[1])
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    VPK(str(PACK)).extract_all(str(STAGE))
    shutil.copy2(bsp, STAGE / "maps" / "island_c2.bsp")
    subprocess.run([str(VPK_EXE), str(STAGE)], cwd=str(STAGE.parent), check=True, capture_output=True)
    packed = STAGE.parent / f"{STAGE.name}.vpk"
    shutil.copy2(packed, PACK)
    shutil.copy2(packed, GAME / "addons" / "island_campaign.vpk")
    print("SWAPPED", bsp)
    print("PACK_BYTES", packed.stat().st_size, "SHA", sha(packed))


if __name__ == "__main__":
    main()
