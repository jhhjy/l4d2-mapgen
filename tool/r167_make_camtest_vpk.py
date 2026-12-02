# -*- coding: utf-8 -*-
"""R167：用最终 wheat_campaign.vpk 的完整内容生成临时相机 VPK。

只替换 maps/wheat_c2.bsp 为相机 BSP，保留全部自定义材质/模型；
不改源包，不覆盖游戏最终包。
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
SOURCE_PACK = MAPS / "wheat_campaign.vpk"
CAM_BSP = MAPS / "campaign" / "wheat_c2_camtest.bsp"
STAGE = Path(r"D:\L4D2_Work\r167_camtest_stage")
TEST_PACK = Path(r"D:\L4D2_Work\r167_camtest_stage.vpk")
OUT = ROOT / "reports" / "r167_camtest_vpk.json"


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容摘要前 16 位。"""
    return hashlib.sha256(data).hexdigest()[:16].upper()


def main() -> None:
    """解包、替换相机 BSP、重打包并审计。"""
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    source = VPK(str(SOURCE_PACK))
    names = sorted(source.filenames())
    old = {n: digest(source[n].read()) for n in names}
    source.extract_all(str(STAGE))
    shutil.copy2(CAM_BSP, STAGE / "maps" / "wheat_c2.bsp")
    subprocess.run([str(VPK_EXE), str(STAGE)], cwd=str(STAGE.parent), check=True, capture_output=True, text=True)
    test = VPK(str(TEST_PACK))
    changed = [n for n in names if digest(test[n].read()) != old[n]]
    if changed != ["maps/wheat_c2.bsp"]:
        raise RuntimeError(f"临时包变化异常 {changed}")
    if digest(test["maps/wheat_c2.bsp"].read()) != digest(CAM_BSP.read_bytes()):
        raise RuntimeError("临时包内不是相机 BSP")
    result = {
        "round": "R167",
        "source_pack_bytes": SOURCE_PACK.stat().st_size,
        "source_pack_sha256": sha(SOURCE_PACK),
        "test_pack": str(TEST_PACK),
        "test_pack_bytes": TEST_PACK.stat().st_size,
        "test_pack_sha256": sha(TEST_PACK),
        "entries": len(names),
        "changed": changed,
        "camera_bsp_sha256": sha(CAM_BSP),
        "all_expected": True,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
