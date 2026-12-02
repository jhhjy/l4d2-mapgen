"""临时生成一张 maze_ascent_navtest 地图，用 logic_script 在引擎里跑 nav 路径测试。

不改正式 maze_ascent，只复制它的 VMF，加一个 logic_script 实体；
VScript 通过 NavMesh.GetNavAreasFromBuildPath 从山脚出生点找路到山顶。
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from srctools.vmf import VMF, Entity, Output

ROOT = Path(__file__).resolve().parent.parent
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
MAPS = ROOT / "maps"


def main() -> None:
    src = MAPS / "maze_ascent.vmf"
    dst = MAPS / "maze_ascent_navtest.vmf"
    vmf = VMF.parse(str(src))
    # logic_script 会自动加载 scripts/vscripts 下的脚本
    script = vmf.create_ent(
        "logic_script",
        targetname="navtest_script",
        vscripts="maze_navtest.nut",
        origin="0 0 0",
    )
    # 等地图和 nav 真正加载后再跑，不能在脚本顶层立刻查 NavMesh
    auto = vmf.create_ent(
        "logic_auto",
        targetname="navtest_auto",
        origin="0 0 0",
    )
    auto.add_out(Output("OnMapSpawn", script, "RunScriptCode", "NavTest()", 3.0))
    with dst.open("w", encoding="utf8") as f:
        vmf.export(f)
    print("written", dst)

    # 只跑 vbsp 就够测试 nav；光照不是重点
    p = subprocess.run(
        [str(GAME / "bin" / "vbsp.exe"), "-game", str(GAME / "left4dead2"), dst.name],
        cwd=MAPS,
        capture_output=True,
        text=True,
    )
    print(p.stdout[-2000:])
    if p.returncode != 0:
        raise SystemExit(f"vbsp failed: {p.returncode}")

    bsp = MAPS / "maze_ascent_navtest.bsp"
    if not bsp.exists():
        raise SystemExit("navtest bsp missing")
    # 把正式 nav 复制成测试图名，几何完全一致，nav 可直接复用
    shutil.copy2(MAPS / "maze_ascent.nav", MAPS / "maze_ascent_navtest.nav")
    print("navtest ready", bsp, bsp.stat().st_size)


if __name__ == "__main__":
    main()
