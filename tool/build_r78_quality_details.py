# -*- coding: utf-8 -*-
"""第78轮：15 图画质与细节增强。

改动分三层：
1. 每图补 12 个主题静态道具，重点让大件道具参与阴影，
   不再像第77轮那样把全部新道具的阴影关掉。
2. 每图补 6 个地面贴花，复用地图里已经存在且验证过的
   dirt/blood/scorch 贴花材质，减少悬浮和缺材质风险。
3. 城市/地铁/迷宫各补 1 个低透明度蒸汽口，增加空气层次。

只改 VMF；旧 BSP 和旧包先备份到 maps/r78_before、maps/r78_packs_before。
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
BACKUP = MAPS / "r78_before"
OUT = ROOT / "reports" / "compile_test" / "r78_build"

NAMES = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]

# 每个主题 12 个新道具：(模型, 锚点正则, 数量, 缩放范围, 是否投射阴影)
PALETTES = {
    "skyscraper": [
        ("models/props_urban/air_conditioner001.mdl", r"air_conditioner", 3, (0.75, 0.95), True),
        ("models/props_urban/garbage_can002.mdl", r"garbage_can", 2, (0.85, 1.05), True),
        ("models/props_street/newspaper_dispensers.mdl", r"newspaper_dispensers", 2, (0.80, 1.00), True),
        ("models/props_foliage/urban_bush01.mdl", r"urban_bush|mall_bush|mall_grass", 3, (0.90, 1.15), True),
        ("models/props_debris/floor_rubble1.mdl", r"swamp_rock|floor_rubble", 2, (0.70, 1.00), True),
    ],
    "metro": [
        ("models/props_foliage/swamp_rock02_grass.mdl", r"swamp_rock", 3, (0.80, 1.10), True),
        ("models/props_fairgrounds/garbage_pile01.mdl", r"garbage_pile", 2, (0.85, 1.05), True),
        ("models/props_fairgrounds/stadium_bench3.mdl", r"stadium_bench", 2, (0.85, 1.00), True),
        ("models/props_urban/ceiling_light001.mdl", r"ceiling_light", 2, (0.90, 1.10), False),
        ("models/props_downtown/side_table.mdl", r"side_table", 1, (0.85, 1.00), True),
        ("models/props_equipment/metalladder002.mdl", r"metalladder", 2, (0.80, 1.00), True),
    ],
    "maze": [
        ("models/props_debris/floor_rubble1.mdl", r"floor_rubble", 6, (0.75, 1.10), True),
        ("models/props_foliage/weed_clump01.mdl", r"weed_clump", 6, (0.85, 1.20), False),
    ],
    "island": [
        ("models/props_foliage/swamp_rock02_grass.mdl", r"swamp_rock", 3, (0.80, 1.10), True),
        ("models/props_foliage/swamp_rock01_grass.mdl", r"swamp_rock", 2, (0.75, 1.00), True),
        ("models/props_foliage/urban_bush01.mdl", r"urban_bush|mall_bush", 2, (0.90, 1.15), True),
        ("models/props_crates/static_crate_40.mdl", r"static_crate", 2, (0.85, 1.00), True),
        ("models/props_urban/tire001.mdl", r"tire", 1, (0.80, 1.00), True),
        ("models/props_fortifications/orange_cone001_reference.mdl", r"orange_cone", 2, (0.90, 1.05), True),
    ],
    "wheat": [
        ("models/props_foliage/swamp_rock02_grass.mdl", r"swamp_rock", 3, (0.80, 1.10), True),
        ("models/props_foliage/swamp_rock01_grass.mdl", r"swamp_rock", 2, (0.75, 1.00), True),
        ("models/props_foliage/weed_clump01.mdl", r"weed_clump", 2, (0.85, 1.20), False),
        ("models/props_unique/haybails_single.mdl", r"haybail", 3, (0.85, 1.05), True),
        ("models/props/de_inferno/wood_fence.mdl", r"wood_fence", 2, (0.90, 1.05), True),
    ],
}

# 每图允许复用的贴花材质。只从原图已有贴花里取，避免新材质缺失。
DECAL_TEXTURES = {
    "skyscraper": ["decals/dirt/dirt1", "decals/blood1"],
    "metro": ["decals/dirt/dirt1", "decals/blood1", "decals/dirtfloor012a"],
    "maze": ["decals/dirt/dirt3", "decals/dirt/dirt1", "decals/scorch1"],
    "island": ["decals/dirt/dirt1", "decals/blood1"],
    "wheat": ["decals/dirt/dirt1", "decals/blood1"],
}

STEAM_THEMES = {"skyscraper", "metro", "maze"}
STEAM_COLOR = {
    "skyscraper": "178 190 204",
    "metro": "180 184 190",
    "maze": "168 180 196",
}

PROP_COUNT = 12
DECAL_COUNT = 6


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


def build_palette(total: int, specs: list[tuple]) -> list[tuple]:
    """把 12 个名额摊到各模型，保证数量稳定。"""
    rows = []
    index = 0
    while index < total:
        for model, pattern, count, scale, shadows in specs:
            for _ in range(count):
                if index >= total:
                    break
                rows.append((model, pattern, scale, shadows))
                index += 1
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    BACKUP.mkdir(parents=True, exist_ok=True)
    report = []
    for name in NAMES:
        th = theme(name)
        vmf_file = vmf_path(name)
        bsp_file = bsp_path(name)
        shutil.copy2(vmf_file, BACKUP / f"{name}.vmf")
        shutil.copy2(bsp_file, BACKUP / f"{name}.bsp")

        vmf = VMF.parse(vmf_file)
        old_props = [
            ent for ent in vmf.entities
            if ent["classname"].casefold() == "prop_static"
        ]
        spawn = next(
            (origin_tuple(ent) for ent in vmf.entities
             if ent["classname"].casefold() == "info_player_start"),
            None,
        )

        # 锚点按模型分组，避免把空调、长椅这种高件随手丢到低处。
        anchors_by_model: dict[str, list[tuple[float, float, float]]] = {}
        all_anchors = []
        for ent in old_props:
            origin = origin_tuple(ent)
            if origin is None:
                continue
            all_anchors.append(origin)
            try:
                model = ent["model"]
            except KeyError:
                model = ""
            anchors_by_model.setdefault(model, []).append(origin)

        # 也收集贴花锚点，蒸汽口优先从贴花位置选地面。
        decal_anchors = []
        for ent in vmf.entities:
            if ent["classname"].casefold() != "infodecal":
                continue
            origin = origin_tuple(ent)
            texture = ent["texture", ""]
            if origin and any(key.split("/")[-1] in texture for key in DECAL_TEXTURES[th]):
                decal_anchors.append((origin, texture))

        rng = random.Random(7800 + sum(map(ord, name)))
        existing = list(all_anchors)
        points = []
        attempts = 0
        palette = build_palette(PROP_COUNT, PALETTES[th])
        while len(points) < PROP_COUNT and attempts < PROP_COUNT * 120:
            attempts += 1
            model, pattern, scale_range, shadows = palette[len(points)]
            matching = []
            for source_model, source_points in anchors_by_model.items():
                if re.search(pattern, source_model, re.I):
                    matching.extend(source_points)
            pool = matching or all_anchors
            if not pool:
                break
            base = rng.choice(pool)
            ang = rng.uniform(0, math.tau)
            dist = rng.uniform(32, 76)
            x = base[0] + math.cos(ang) * dist
            y = base[1] + math.sin(ang) * dist
            z = base[2]
            if not (-30000 < x < 30000 and -30000 < y < 30000):
                continue
            if spawn and math.hypot(x - spawn[0], y - spawn[1]) < 360:
                continue
            # 不按 spawn 的 Z 差过滤：地铁/迷宫有上下层站台，
            # 道具锚点本身就在各自楼层的地面，按 X/Y 避让出生点即可。
            if any(math.hypot(x - e[0], y - e[1]) < 56 for e in existing):
                continue
            points.append((x, y, z, rng.uniform(0, 360), rng.uniform(*scale_range),
                           model, shadows))
            existing.append((x, y, z))

        # 贴花：复用原图已有 dirt/blood/scorch 的落点，偏移 18~60，
        # 这样不会凭感觉把贴花放到半空。
        decals = []
        used_decals = []
        candidates = [(o, t) for o, t in decal_anchors
                      if any(k.split("/")[-1] in t for k in DECAL_TEXTURES[th])]
        attempts = 0
        while len(decals) < DECAL_COUNT and candidates and attempts < DECAL_COUNT * 100:
            attempts += 1
            base, _ = rng.choice(candidates)
            ang = rng.uniform(0, math.tau)
            dist = rng.uniform(18, 60)
            x = base[0] + math.cos(ang) * dist
            y = base[1] + math.sin(ang) * dist
            z = base[2]
            if spawn and math.hypot(x - spawn[0], y - spawn[1]) < 180:
                continue
            if any(math.hypot(x - e[0], y - e[1]) < 16 for e in used_decals):
                continue
            texture = rng.choice(DECAL_TEXTURES[th])
            used_decals.append((x, y, z))
            decals.append((x, y, z, texture))

        # 城市/地铁/迷宫补一个低透明度蒸汽口，让空气里有层次。
        steams = []
        if th in STEAM_THEMES:
            steam_base = None
            for origin, _ in decal_anchors:
                if spawn and math.hypot(origin[0] - spawn[0], origin[1] - spawn[1]) < 220:
                    continue
                steam_base = origin
                break
            if steam_base is None and decal_anchors:
                steam_base = decal_anchors[0][0]
            if steam_base:
                steams.append((steam_base[0], steam_base[1], steam_base[2] + 4))

        # 写回 VMF 前先创建实体；道具都用 solid=0，不参与碰撞。
        # 注意：prop_static 没有 scale 键，缩放只能靠模型本身；
        # 这里不写无效的 scale，改为显式打开顶点光照，配合 vrad
        # 的 -StaticPropLighting 让道具吃到更细的烘焙光。
        for x, y, z, yaw, scale, model, shadows in points:
            vmf.create_ent(
                "prop_static",
                model=model,
                origin=f"{x:.2f} {y:.2f} {z:.2f}",
                angles=f"0.00 {yaw:.2f} 0.00",
                skin="0",
                solid="0",
                disableshadows="0" if shadows else "1",
                disablevertexlighting="0",
                disableselfshadowing="0" if shadows else "1",
                ignorenormals="1" if "foliage" in model or "weed" in model else "0",
                fadescale="1",
                fademindist="-1",
                fademaxdist="0",
            )
        for x, y, z, texture in decals:
            vmf.create_ent(
                "infodecal",
                texture=texture,
                origin=f"{x:.2f} {y:.2f} {z:.2f}",
            )
        for x, y, z in steams:
            vmf.create_ent(
                "env_steam",
                origin=f"{x:.2f} {y:.2f} {z:.2f}",
                angles="0 0 0",
                StartSize="10",
                EndSize="32",
                JetLength="128",
                Opacity="24",
                Speed="65",
                spawnrate="9",
                rendercolor=STEAM_COLOR[th],
            )

        # 保持原 mapversion，避免 Hammer 升级时打乱 VMF 版本。
        vmf_file.write_text(vmf.export(inc_version=False), encoding="cp1251")

        report.append({
            "map": name,
            "theme": th,
            "old_props": len(old_props),
            "added_props": len(points),
            "new_props": len(old_props) + len(points),
            "shadowed_props": sum(1 for p in points if p[6]),
            "added_decals": len(decals),
            "added_steam": len(steams),
            "spawn": spawn,
            "points": [
                {"model": model, "origin": [round(x, 2), round(y, 2), round(z, 2)],
                 "shadows": bool(shadows)}
                for x, y, z, _, scale, model, shadows in points
            ],
            "decals": [
                {"texture": texture, "origin": [round(x, 2), round(y, 2), round(z, 2)]}
                for x, y, z, texture in decals
            ],
            "steam": [[round(x, 2), round(y, 2), round(z, 2)] for x, y, z in steams],
        })
        print(
            f"{name}: props {len(old_props)}->{len(old_props)+len(points)} "
            f"shadowed={sum(1 for p in points if p[6])} decals+{len(decals)} steam+{len(steams)}",
            flush=True,
        )

    out = ROOT / "reports" / "compile_test" / "r78_build.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"WROTE {out.relative_to(ROOT)} maps={len(report)} "
        f"props+{sum(r['added_props'] for r in report)} "
        f"decals+{sum(r['added_decals'] for r in report)} "
        f"steam+{sum(r['added_steam'] for r in report)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
