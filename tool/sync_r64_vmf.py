# -*- coding: utf-8 -*-
"""第65轮：把第64轮的曝光、雾色、出生点清草同步回 VMF。

只改 VMF 的实体键值和实体块，不动 brush/displacement。
- 已有 env_tonemap_controller 的图：只改 logic_auto 的 SetAutoExposure 参数；
- 迷宫/海岛没有控制器的图：追加 env_tonemap_controller + logic_auto；
- 所有图统一 fogcolor/fogcolor2；
- 删除出生点半径内的 og_weed_* 实体；海岛 c1 用 520，其余 420。

原 VMF 备份在 maps/r65_vmf_backup。
"""
from __future__ import annotations

import argparse
import math
import re
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
BACKUP = ROOT / "maps" / "r65_vmf_backup"

CITY = {"skyscraper_c1", "skyscraper_c2", "skyscraper_c3"}
METRO = {"metro_c1", "metro_c2", "metro_c3"}
MAZE = {"maze_alone", "maze_c2", "maze_c3"}
ISLAND = {"island_c1", "island_c2", "island_c3"}
WHEAT = {"wheat_c1", "wheat_c2", "wheat_c3"}
ALL_MAPS = sorted(CITY | METRO | MAZE | ISLAND | WHEAT)

EXPOSURE = {
    **{m: (0.55, 1.45) for m in CITY},
    **{m: (0.90, 2.50) for m in METRO},
    **{m: (0.70, 1.80) for m in MAZE},
    **{m: (0.85, 1.70) for m in ISLAND},
    **{m: (1.25, 2.40) for m in WHEAT},
}

FOG = {
    **{m: "150 156 168" for m in CITY},
    "metro_c1": "124 136 148",
    "metro_c2": "112 124 136",
    "metro_c3": "112 124 136",
    **{m: "98 110 132" for m in MAZE},
    **{m: "176 200 216" for m in ISLAND},
    **{m: "226 219 199" for m in WHEAT},
}


def entity_blocks(text: str):
    """Yield (start, end, block) for every root-level entity block."""
    for m in re.finditer(r"(?m)^[ \t]*entity[ \t]*\n[ \t]*\{", text):
        start = m.start()
        brace = text.find("{", m.start(), m.end())
        depth = 0
        i = brace
        in_string = False
        while i < len(text):
            ch = text[i]
            if ch == '"' and (i == 0 or text[i - 1] != "\\"):
                in_string = not in_string
            elif not in_string:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        yield start, i + 1, text[start:i + 1]
                        break
            i += 1


def get_val(block: str, key: str):
    m = re.search(r'"' + re.escape(key) + r'"\s+"([^"]*)"', block)
    return m.group(1) if m else None


def remove_spawn_weeds(text: str, radius: float):
    starts = []
    for _, _, block in entity_blocks(text):
        if get_val(block, "classname") != "info_player_start":
            continue
        try:
            starts.append(tuple(map(float, get_val(block, "origin").split())))
        except Exception:
            pass
    if not starts:
        return text, 0
    spans = []
    for start, end, block in entity_blocks(text):
        tn = get_val(block, "targetname") or ""
        if not tn.startswith("og_weed_"):
            continue
        try:
            x, y, z = map(float, (get_val(block, "origin") or "").split())
        except Exception:
            continue
        if any(math.hypot(x - sx, y - sy) < radius for sx, sy, _ in starts):
            spans.append((start, end))
    if not spans:
        return text, 0
    parts = []
    pos = 0
    for start, end in spans:
        parts.append(text[pos:start])
        pos = end
    parts.append(text[pos:])
    return "".join(parts), len(spans)


def append_tonemap(text: str, lo: float, hi: float):
    ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', text)]
    nid = max(ids) + 1 if ids else 1
    target = "r64_tonemap"
    block = f'''

entity
{{
	"id" "{nid}"
	"classname" "env_tonemap_controller"
	"targetname" "{target}"
	"spawnflags" "0"
}}
entity
{{
	"id" "{nid + 1}"
	"classname" "logic_auto"
	"spawnflags" "0"
	"OnMapSpawn" "{target},SetAutoExposureMin,{lo:.2f},0,-1"
	"OnMapSpawn" "{target},SetAutoExposureMax,{hi:.2f},0,-1"
	"OnMapSpawn" "{target},SetTonemapRate,0.25,0,-1"
}}
'''
    return text.rstrip() + block, 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    names = [args.only] if args.only else ALL_MAPS
    BACKUP.mkdir(parents=True, exist_ok=True)

    for name in names:
        if name not in ALL_MAPS:
            raise SystemExit(f"unknown map {name}")
        path = CAMPAIGN / f"{name}.vmf"
        if not path.exists():
            print(f"{name}: VMF missing")
            continue
        bak = BACKUP / f"{name}.vmf"
        if not bak.exists():
            shutil.copy2(path, bak)

        text = path.read_text(encoding="utf-8", errors="ignore")
        lo, hi = EXPOSURE[name]
        has_tone = "env_tonemap_controller" in text
        has_auto = "SetAutoExposureMin" in text and "SetAutoExposureMax" in text

        if has_tone and has_auto:
            text, nmin = re.subn(r"(SetAutoExposureMin,)([0-9.]+)", lambda m: m.group(1) + f"{lo:.2f}", text)
            text, nmax = re.subn(r"(SetAutoExposureMax,)([0-9.]+)", lambda m: m.group(1) + f"{hi:.2f}", text)
            added = 0
            changed = nmin + nmax
        else:
            text, added = append_tonemap(text, lo, hi)
            changed = 0

        fog_before = len(re.findall(r'"fogcolor"\s+"[^"]*"', text))
        text = re.sub(r'("fogcolor"\s+)"[^"]*"', lambda m: m.group(1) + f'"{FOG[name]}"', text)
        text = re.sub(r'("fogcolor2"\s+)"[^"]*"', lambda m: m.group(1) + f'"{FOG[name]}"', text)

        radius = 520.0 if name == "island_c1" else 420.0
        text, weeds = remove_spawn_weeds(text, radius)

        if not args.dry_run:
            path.write_text(text, encoding="utf-8")
        print(f"{name}: tone_changed={changed} added_entities={added} "
              f"fog_keys={fog_before} spawn_weeds_removed={weeds} radius={radius:.0f}")


if __name__ == "__main__":
    main()
