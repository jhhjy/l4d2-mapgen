# -*- coding: utf-8 -*-
"""第61轮：把三章麦田从「暖橙晴天」推向「苍白尘霾阴天」。

改动：
1. light_environment 的太阳光与天光去橙、提亮、降对比；
2. env_fog_controller 的雾色改乳白灰黄，雾更早、更浓；
3. worldspawn 换自定义天空 sky_r61_pale2_hdr；
4. env_sun 降亮度/缩小光晕，避免橙色太阳；
5. logic_auto 把 2D 天空盒雾化系数拉到 0.7，压掉原版蓝天。
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "maps" / "campaign"
OUT = ROOT / "maps" / "r61_apply.json"

REPL = [
    ('"skyname" "sky_l4d_c1_1_hdr"', '"skyname" "sky_r61_pale2_hdr"'),
    ('"_ambient" "50 62 88 10"', '"_ambient" "78 80 74 30"'),
    ('"_ambientHDR" "50 62 88 10"', '"_ambientHDR" "78 80 74 30"'),
    ('"_light" "255 200 135 60"', '"_light" "255 244 220 180"'),
    ('"_lightHDR" "255 200 135 60"', '"_lightHDR" "255 244 220 180"'),
    ('"fogcolor" "205 190 164"', '"fogcolor" "220 216 202"'),
    ('"fogcolor2" "205 190 164"', '"fogcolor2" "220 216 202"'),
    ('"fogstart" "1800"', '"fogstart" "1200"'),
    ('"fogend" "8000"', '"fogend" "6500"'),
    ('"fogmaxdensity" "0.85"', '"fogmaxdensity" "0.90"'),
    ('"suncolor" "255 195 140"', '"suncolor" "242 236 220"'),
    ('"overlaysize" "64"', '"overlaysize" "32"'),
    ('"size" "20"', '"size" "16"'),
    # light_environment 与 env_sun 共用 -8 的低角度，抬到 -24 缩短长影。
    ('"pitch" "-8"', '"pitch" "-24"'),
]


def patch_one(path: Path) -> dict:
    bak = path.with_suffix(path.suffix + ".bak-r61")
    if not bak.exists():
        shutil.copy2(path, bak)
    text = path.read_text(encoding="utf-8", errors="replace")
    counts = {}
    for old, new in REPL:
        n = text.count(old)
        counts[old] = n
        if n:
            text = text.replace(old, new)

    # 给雾控制器一个 targetname，供 logic_auto 调用天空盒雾化。
    if '"classname" "env_fog_controller"' in text and '"targetname" "fog_global"' not in text:
        text = text.replace(
            '"classname" "env_fog_controller"\n\t"farz"',
            '"classname" "env_fog_controller"\n\t"targetname" "fog_global"\n\t"farz"',
            1,
        )
        counts["targetname fog_global"] = 1

    # 在 logic_auto 的第一条 OnMapSpawn 前插入天空盒雾化输入。
    hook = '\t\t"OnMapSpawn" "tonemap_global,SetAutoExposureMin,1.0,0,-1"'
    if hook in text and "Set2DSkyboxFogFactor" not in text:
        text = text.replace(
            hook,
            '\t\t"OnMapSpawn" "fog_global,Set2DSkyboxFogFactor,0.7,0,-1"\n' + hook,
            1,
        )
        counts["skybox fog output"] = 1

    # 提一点自动曝光下限，让逆光麦田不要被压得太暗。
    text = text.replace(
        '"OnMapSpawn" "tonemap_global,SetAutoExposureMin,1.0,0,-1"',
        '"OnMapSpawn" "tonemap_global,SetAutoExposureMin,1.25,0,-1"',
    )
    text = text.replace(
        '"OnMapSpawn" "tonemap_global,SetAutoExposureMax,2.5,0,-1"',
        '"OnMapSpawn" "tonemap_global,SetAutoExposureMax,2.4,0,-1"',
    )

    path.write_text(text, encoding="utf-8")
    return counts


def main() -> int:
    result = {}
    for name in ("wheat_c1.vmf", "wheat_c2.vmf", "wheat_c3.vmf"):
        p = MAPS / name
        result[name] = patch_one(p)
        print(name, result[name])
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
