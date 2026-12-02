# 城市 c1 最终收口：旧沥青统一替换为自定义深灰路面，并把冷灰曝光再压低一档。
# 只改材质引用和光照键，不动道路几何。
from __future__ import annotations

import re
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "skyscraper_c1.vmf"
BACKUP = ROOT / "maps" / "r80_final_c1_before_finalgrade"


def set_key(text: str, key: str, value: str) -> str:
    pattern = re.compile(r'("' + re.escape(key) + r'"\s*")[^"]*(")')
    if not pattern.search(text):
        print(f"WARN: key not found: {key}")
        return text
    return pattern.sub(lambda m: m.group(1) + value + m.group(2), text)


def main() -> None:
    BACKUP.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(VMF, BACKUP / f"skyscraper_c1_before_finalgrade_{stamp}.vmf")

    text = VMF.read_text(errors="ignore")

    # 1) 旧主路/支路的黑沥青全部换成自定义路面，和 c2/c3 口径一致。
    before = len(re.findall(r"concrete/blacktop_ext_0[1-5]", text))
    text = re.sub(r"concrete/blacktop_ext_0[1-5]", "coord2map/city_asphalt_plain", text)
    print(f"blacktop faces replaced: {before}")

    # 2) 冷灰光照：亮度略降、蓝色略抬，避免墙面被暖日光洗成奶油白。
    light = "148 166 190 470"
    ambient = "56 66 82 190"
    for key in ("_light", "_lightHDR"):
        text = set_key(text, key, light)
    for key in ("_ambient", "_ambientHDR"):
        text = set_key(text, key, ambient)

    # 3) 雾更蓝更紧，远处楼体不糊成白墙。
    text = set_key(text, "fogcolor", "84 96 112")
    text = set_key(text, "fogcolor2", "84 96 112")
    text = set_key(text, "fogstart", "420")
    text = set_key(text, "fogend", "4000")

    # 4) 太阳去暖、柔化阴影。
    text = set_key(text, "suncolor", "238 204 168")
    text = set_key(text, "size", "16")
    text = set_key(text, "color", "96 102 114")

    # 5) 曝光上限从 1.12 压到 0.98，对应“整体过曝”的直接修正。
    text = set_key(text, "SetAutoExposureMin", "0.32")
    text = set_key(text, "SetAutoExposureMax", "0.98")

    VMF.write_text(text)
    print("c1 final grade written")


if __name__ == "__main__":
    main()
