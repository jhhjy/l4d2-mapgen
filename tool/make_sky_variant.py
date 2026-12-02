"""生成只换天空盒/雾参数的测试 BSP 到游戏 maps 目录，供实拍 A/B。

不重烘 lightmap，只改 BSP 实体键值；nav 直接复制。
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import srctools.bsp as bsp_mod

ROOT = Path(__file__).resolve().parent.parent
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
SRC = ROOT / "maps" / "wheat_c1.bsp"


def make(name: str, sky: str, fog: dict[str, str] | None = None) -> None:
    bsp = bsp_mod.BSP(str(SRC))
    bsp.ents.spawn["skyname"] = sky
    if fog:
        ents = [e for e in bsp.ents.entities if e["classname"] == "env_fog_controller"]
        for e in ents:
            for k, v in fog.items():
                e[k] = v
    dest = GAME / "maps" / f"{name}.bsp"
    bsp.save(str(dest))
    nav = SRC.with_suffix(".nav")
    if nav.exists():
        shutil.copy2(nav, dest.with_suffix(".nav"))
    print(f"{name}: {dest.stat().st_size} B sky={sky} fog={fog}")


def main() -> int:
    skies = {
        "wheat_sky_a": "sky_l4d_c1_1_hdr",
        "wheat_sky_b": "sky_l4d_c4m1_hdr",
        "wheat_sky_c": "sky_l4d_c1_2_hdr",
    }
    for name, sky in skies.items():
        make(name, sky)
    # 雾的 A/B 先叠在 c1_1 天空上：近雾、压低地平线
    make("wheat_sky_a_fog", "sky_l4d_c1_1_hdr", {
        "fogcolor": "205 190 164",
        "fogcolor2": "205 190 164",
        "fogstart": "1600",
        "fogend": "6500",
        "fogmaxdensity": "0.9",
    })
    print("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
