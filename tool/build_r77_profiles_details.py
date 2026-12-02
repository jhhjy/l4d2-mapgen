# -*- coding: utf-8 -*-
"""第77轮：15 图天气剖面 + 地形细节。

天气只改 light_environment / env_sun / env_fog_controller：
雾色、雾距、太阳色、天空光、环境光按五个主题分别调，不动曝光。
地形在已有地面道具锚点附近补 10 个碎石/植被/杂物静态道具，
保留出生点 420 净空；只改 VMF，随后统一整图编译。
"""
from __future__ import annotations

import json
import math
import random
import re
import shutil
from pathlib import Path

from srctools import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
BACKUP = MAPS / "r77_before"
OUT = ROOT / "reports" / "compile_test" / "r77_build"

NAMES = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]

PROFILES = {
    "skyscraper": {
        "light": "225 234 245 680",
        "ambient": "112 122 140 300",
        "sun": "240 210 170",
        "sun_size": "20",
        "fog": "148 158 172",
        "fog_start": "450",
        "fog_end": "4400",
        "fog_max": "1",
    },
    "metro": {
        "light": "235 228 214 560",
        "ambient": "128 138 154 280",
        "sun": "230 235 240",
        "sun_size": "10",
        "fog": "118 130 144",
        "fog_start": "520",
        "fog_end": "7400",
        "fog_max": "1",
    },
    "maze": {
        "light": "150 168 192 180",
        "ambient": "48 54 66 90",
        "sun": None,
        "sun_size": None,
        "fog": "104 118 140",
        "fog_start": "180",
        "fog_end": "3600",
        "fog_max": "0.95",
    },
    "island": {
        "light": "255 238 206 720",
        "ambient": "132 152 164 320",
        "sun": "255 224 176",
        "sun_size": "18",
        "fog": "184 208 222",
        "fog_start": "650",
        "fog_end": "6000",
        "fog_max": "1",
    },
    "wheat": {
        "light": "255 234 198 190",
        "ambient": "88 82 70 40",
        "sun": "255 214 158",
        "sun_size": "20",
        "fog": "232 220 194",
        "fog_start": "1000",
        "fog_end": "6000",
        "fog_max": "0.92",
    },
}

DETAIL_MODELS = {
    "skyscraper": [
        "models/props_foliage/urban_bush01.mdl",
        "models/props_foliage/urban_fern01.mdl",
        "models/props_foliage/weed_patch01.mdl",
    ],
    "metro": [
        "models/props_foliage/swamp_rock02_grass.mdl",
        "models/props_foliage/swamp_rock02.mdl",
        "models/props_fairgrounds/garbage_pile01.mdl",
    ],
    "maze": [
        "models/props_debris/floor_rubble1.mdl",
        "models/props_foliage/weed_clump01.mdl",
    ],
    "island": [
        "models/props_foliage/swamp_rock02_grass.mdl",
        "models/props_foliage/swamp_rock01_grass.mdl",
        "models/props_foliage/urban_bush01.mdl",
    ],
    "wheat": [
        "models/props_foliage/swamp_rock02_grass.mdl",
        "models/props_foliage/swamp_rock01_grass.mdl",
        "models/props_foliage/weed_clump01.mdl",
    ],
}

ANCHOR_PATTERNS = {
    "skyscraper": re.compile(r"urban_bush|urban_fern|weed_patch", re.I),
    "metro": re.compile(r"swamp_rock|garbage_pile", re.I),
    "maze": re.compile(r"floor_rubble|weed_clump", re.I),
    "island": re.compile(r"swamp_rock|urban_bush", re.I),
    "wheat": re.compile(r"swamp_rock|weed_clump|haybail", re.I),
}

DETAIL_COUNT = 10


def theme(name: str) -> str:
    return name.split("_")[0]


def vmf_path(name: str) -> Path:
    p = CAMPAIGN / f"{name}.vmf"
    return p if p.exists() else MAPS / f"{name}.vmf"


def bsp_path(name: str) -> Path:
    p = CAMPAIGN / f"{name}.bsp"
    return p if p.exists() else MAPS / f"{name}.bsp"


def origin_tuple(ent) -> tuple[float, float, float] | None:
    try:
        return tuple(map(float, ent["origin"].split()))
    except (KeyError, ValueError):
        return None


def apply_weather(vmf: VMF, profile: dict) -> int:
    changed = 0
    for ent in vmf.entities:
        cls = ent["classname"].casefold()
        if cls == "light_environment":
            ent["_light"] = profile["light"]
            ent["_ambient"] = profile["ambient"]
            ent["_lightHDR"] = profile["light"]
            ent["_ambientHDR"] = profile["ambient"]
            ent["_lightscaleHDR"] = "1"
            changed += 1
        elif cls == "env_sun" and profile.get("sun"):
            ent["suncolor"] = profile["sun"]
            ent["size"] = profile["sun_size"]
            changed += 1
        elif cls == "env_fog_controller":
            ent["fogcolor"] = profile["fog"]
            ent["fogcolor2"] = profile["fog"]
            ent["fogstart"] = profile["fog_start"]
            ent["fogend"] = profile["fog_end"]
            ent["fogmaxdensity"] = profile["fog_max"]
            changed += 1
    return changed


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    BACKUP.mkdir(parents=True, exist_ok=True)
    report = []
    for name in NAMES:
        prof = PROFILES[theme(name)]
        vmf_file = vmf_path(name)
        bsp_file = bsp_path(name)
        shutil.copy2(vmf_file, BACKUP / f"{name}.vmf")
        shutil.copy2(bsp_file, BACKUP / f"{name}.bsp")

        vmf = VMF.parse(vmf_file)
        weather_changed = apply_weather(vmf, prof)

        spawn = None
        for ent in vmf.entities:
            if ent["classname"].casefold() == "info_player_start":
                spawn = origin_tuple(ent)
                break

        props = [
            ent for ent in vmf.entities
            if ent["classname"].casefold() == "prop_static"
        ]
        anchors = []
        for ent in props:
            try:
                model = ent["model"]
            except KeyError:
                model = ""
            origin = origin_tuple(ent)
            if origin and ANCHOR_PATTERNS[theme(name)].search(model):
                anchors.append((model, origin))

        rng = random.Random(7700 + sum(map(ord, name)))
        existing = [o for _, o in anchors]
        new_props = []
        attempts = 0
        while len(new_props) < DETAIL_COUNT and attempts < DETAIL_COUNT * 40 and anchors:
            attempts += 1
            base = rng.choice(anchors)[1]
            ang = rng.uniform(0, math.tau)
            r = rng.uniform(38, 92)
            x = base[0] + math.cos(ang) * r
            y = base[1] + math.sin(ang) * r
            z = base[2]
            if not (-16000 < x < 16000 and -16000 < y < 16000):
                continue
            if spawn and math.hypot(x - spawn[0], y - spawn[1]) < 420:
                continue
            if spawn and abs(z - spawn[2]) > 120:
                continue
            if any(math.hypot(x - e[0], y - e[1]) < 52 for e in existing):
                continue
            model = DETAIL_MODELS[theme(name)][len(new_props) % len(DETAIL_MODELS[theme(name)])]
            new_props.append((x, y, z, rng.uniform(0, 360), model))
            existing.append((x, y, z))

        for x, y, z, yaw, model in new_props:
            vmf.create_ent(
                "prop_static",
                model=model,
                origin=f"{x:.2f} {y:.2f} {z:.2f}",
                angles=f"0.00 {yaw:.2f} 0.00",
                skin="0",
                solid="0",
                disableshadows="1",
                fadescale="1",
                fademindist="0",
                fademaxdist="0",
            )

        # 保持原文件版本号，不改 Hammer 的 mapversion。
        vmf_file.write_text(vmf.export(inc_version=False), encoding="cp1251")

        old_count = len(props)
        new_count = len(props) + len(new_props)
        report.append({
            "map": name,
            "theme": theme(name),
            "profile": prof,
            "weather_entities_changed": weather_changed,
            "old_props": old_count,
            "added": len(new_props),
            "new_props": new_count,
            "anchors": len(anchors),
            "spawn": spawn,
            "points": [
                {"model": m, "origin": [round(x, 2), round(y, 2), round(z, 2)]}
                for x, y, z, _, m in new_props
            ],
        })
        print(
            f"{name}: weather={theme(name)} entities={weather_changed} "
            f"props {old_count}->{new_count} (+{len(new_props)})",
            flush=True,
        )

    out = ROOT / "reports" / "compile_test" / "r77_build.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"WROTE {out.relative_to(ROOT)} maps={len(report)} "
        f"added={sum(r['added'] for r in report)} total={sum(r['new_props'] for r in report)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
