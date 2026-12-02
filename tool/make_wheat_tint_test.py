"""生成一个临时材质覆盖 VPK，用更冷、更浅的麦色做 A/B。

只用于实拍对比；确认后再决定是否写进正式的 overgrowth_assets.vpk。
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "tool" / "overgrowth_vpk" / "materials" / "models" / "props_foliage" / "wheatfield01.vmt"
TMP = ROOT / "tool" / "r59_tint"
VPK = ROOT / "tool" / "r59_tint.vpk"
GAME_ADDONS = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons")
VPKTOOL = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe")


def main() -> int:
    if TMP.exists():
        shutil.rmtree(TMP)
    (TMP / "materials" / "models" / "props_foliage").mkdir(parents=True)
    text = SRC.read_text(encoding="utf-8", errors="ignore")
    text = text.replace('$color2 "[1.12 1.06 0.86]"', '$color2 "[1.15 1.09 0.96]"')
    (TMP / "materials" / "models" / "props_foliage" / "wheatfield01.vmt").write_text(text, encoding="utf-8")
    print("variant color:", '[1.15 1.09 0.96]')
    # vpk 创建：vpk <dirname>，输出在 dirname 的父目录
    p = subprocess.run([str(VPKTOOL), str(TMP)], capture_output=True, text=True)
    print(p.returncode, p.stdout[-300:], p.stderr[-300:])
    if not VPK.exists():
        print("missing", VPK)
        return 1
    shutil.copy2(VPK, GAME_ADDONS / "zz_r59_wheat_tint.vpk")
    print("installed", GAME_ADDONS / "zz_r59_wheat_tint.vpk")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
