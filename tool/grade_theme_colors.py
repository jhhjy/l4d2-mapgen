# 给地铁/迷宫/海岛/麦田共 12 张图做主题色彩统一（只改光照、雾、阴影、曝光）。
# 不动机刷/道路几何，避免破坏现有 PVS 与关卡流程；编译时用 vbsp -onlyents + vrad -both。
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from srctools import VMF, Keyvalues
from srctools.vmf import Output

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps" / "campaign"
BACKUP = ROOT / "maps" / "r80_theme_color_before"
BACKUP.mkdir(parents=True, exist_ok=True)

THEMES = {
    "metro": {
        "light": "215 228 242 520", "ambient": "100 112 126 240",
        "fog": "85 98 114", "fogstart": "420", "fogend": "5200",
        "sun": "214 226 242", "shadow": "90 98 112", "dist": "64",
        "exp_min": "0.85", "exp_max": "2.35",
    },
    "maze": {
        "light": "138 156 180 185", "ambient": "42 50 62 95",
        "fog": "86 100 120", "fogstart": "220", "fogend": "3800",
        "sun": None, "shadow": "76 84 96", "dist": "64",
        "exp_min": "0.56", "exp_max": "1.52",
    },
    "island": {
        "light": "255 240 212 700", "ambient": "138 156 166 330",
        "fog": "190 214 226", "fogstart": "700", "fogend": "6200",
        "sun": "255 230 186", "shadow": "96 104 110", "dist": "64",
        "exp_min": "0.95", "exp_max": "1.95",
    },
    "wheat": {
        "light": "255 224 180 450", "ambient": "96 82 62 220",
        "fog": "214 194 164", "fogstart": "650", "fogend": "5200",
        "sun": "255 206 148", "shadow": "90 86 78", "dist": "64",
        "exp_min": "1.45", "exp_max": "2.95",
    },
}

MAPS_BY_THEME = {
    "metro": ["metro_c1", "metro_c2", "metro_c3"],
    "maze": ["maze_alone", "maze_c2", "maze_c3"],
    "island": ["island_c1", "island_c2", "island_c3"],
    "wheat": ["wheat_c1", "wheat_c2", "wheat_c3"],
}


def grade(name: str, cfg: dict) -> None:
    src = MAPS / f"{name}.vmf"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(src, BACKUP / f"{name}_before_color_{stamp}.vmf")
    bsp = MAPS / f"{name}.bsp"
    if bsp.exists():
        shutil.copy2(bsp, BACKUP / f"{name}_before_color_{stamp}.bsp")

    vmf = VMF.parse(Keyvalues.parse(src.read_text(errors="ignore")))
    for ent in vmf.entities:
        cls = ent["classname"]
        if cls == "light_environment":
            ent["_light"] = cfg["light"]
            ent["_lightHDR"] = cfg["light"]
            ent["_ambient"] = cfg["ambient"]
            ent["_ambientHDR"] = cfg["ambient"]
        elif cls == "env_sun" and cfg["sun"] is not None:
            ent["suncolor"] = cfg["sun"]
        elif cls == "env_fog_controller":
            ent["fogcolor"] = cfg["fog"]
            ent["fogcolor2"] = cfg["fog"]
            ent["fogstart"] = cfg["fogstart"]
            ent["fogend"] = cfg["fogend"]
        elif cls == "shadow_control":
            ent["color"] = cfg["shadow"]
            ent["dist"] = cfg["dist"]
        elif cls == "logic_auto":
            ent.outputs = [o for o in ent.outputs if "AutoExposure" not in o.input]
            ent.outputs.append(Output("OnMapSpawn", "map_tonemap", "SetAutoExposureMin", cfg["exp_min"], comma_sep=True))
            ent.outputs.append(Output("OnMapSpawn", "map_tonemap", "SetAutoExposureMax", cfg["exp_max"], comma_sep=True))

    src.write_text(str(vmf.export()))
    print(f"{name}: color updated")


if __name__ == "__main__":
    for theme, names in MAPS_BY_THEME.items():
        for name in names:
            grade(name, THEMES[theme])
