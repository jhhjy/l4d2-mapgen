# 按城市 c1 的冷灰色彩口径，给 c2/c3 统一光照/雾/曝光，并把旧沥青换成自定义深灰沥青。
# 只改材质和色彩实体，不动建筑体量与关卡流程。
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from srctools import VMF, Keyvalues
from srctools.vmf import Output

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps" / "campaign"
BACKUP = ROOT / "maps" / "r80_colorgrade_before"
BACKUP.mkdir(parents=True, exist_ok=True)

LIGHT = "158 175 196 520"
AMBIENT = "62 72 88 210"
FOG = "92 104 120"
SUN = "255 206 156"
SHADOW = "104 110 122"
EXPOSURE_MIN = "0.38"
EXPOSURE_MAX = "1.12"
ROAD_MATS = {
    "concrete/blacktop_ext_01",
    "concrete/blacktop_ext_02",
    "concrete/blacktop_ext_03",
    "concrete/blacktop_ext_04",
    "concrete/blacktop_ext_05",
}
NEW_ROAD = "coord2map/city_asphalt_plain"


def grade(name: str) -> None:
    src = MAPS / f"{name}.vmf"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(src, BACKUP / f"{name}_before_colorroad_{stamp}.vmf")
    bsp = MAPS / f"{name}.bsp"
    if bsp.exists():
        shutil.copy2(bsp, BACKUP / f"{name}_before_colorroad_{stamp}.bsp")

    vmf = VMF.parse(Keyvalues.parse(src.read_text(errors="ignore")))

    for ent in vmf.entities:
        cls = ent["classname"]
        if cls == "light_environment":
            ent["_light"] = LIGHT
            ent["_lightHDR"] = LIGHT
            ent["_ambient"] = AMBIENT
            ent["_ambientHDR"] = AMBIENT
        elif cls == "env_sun":
            ent["suncolor"] = SUN
            ent["size"] = "18"
        elif cls == "env_fog_controller":
            ent["fogcolor"] = FOG
            ent["fogcolor2"] = FOG
            ent["fogstart"] = "450"
            ent["fogend"] = "4200"
        elif cls == "shadow_control":
            ent["color"] = SHADOW
            ent["dist"] = "64"
        elif cls == "logic_auto":
            # 连接保存在 Entity.outputs 列表里，按输入名替换。
            ent.outputs = [o for o in ent.outputs if "AutoExposure" not in o.input]
            ent.outputs.append(Output("OnMapSpawn", "map_tonemap", "SetAutoExposureMin", EXPOSURE_MIN, comma_sep=True))
            ent.outputs.append(Output("OnMapSpawn", "map_tonemap", "SetAutoExposureMax", EXPOSURE_MAX, comma_sep=True))

    replaced = 0
    for brush in vmf.brushes:
        for side in brush.sides:
            if side.mat in ROAD_MATS:
                side.mat = NEW_ROAD
                replaced += 1

    out = MAPS / f"{name}.vmf"
    out.write_text(str(vmf.export()))
    print(f"{name}: replaced_road_sides={replaced}, written={out}")


if __name__ == "__main__":
    for n in ("skyscraper_c2", "skyscraper_c3"):
        grade(n)
