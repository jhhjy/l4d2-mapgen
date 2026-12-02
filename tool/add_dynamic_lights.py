"""给 BSP 追加运行期动态灯，提亮暗部但不改光照贴图/几何/NAV。

light_dynamic 是纯运行期光源：不改烘焙 lightmap，不会触发 vrad 黑图问题；
适合夜景/室内图的“路灯光池”，也适合麦田这种 predawn 暗图。
"""
from __future__ import annotations

import argparse
import shutil
import struct
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")

# (x, y, z, r, g, b, distance, brightness)
LIGHTS = {
    "skyscraper_c1": [
        (-2500, -2200, 640, 255, 190, 130, 1050, 4),
        (-2800, -2600, 640, 255, 190, 130, 1050, 4),
        (2400, 2200, 640, 255, 200, 145, 1050, 4),
        (1200, 2600, 760, 255, 200, 145, 1100, 4),
        (3000, 3000, 680, 255, 190, 130, 1050, 4),
    ],
    "skyscraper_c2": [
        (-1237, 2043, 560, 255, 190, 130, 950, 4),
        (-1456, 2188, 560, 255, 190, 130, 950, 4),
        (-1016, 1982, 560, 255, 190, 130, 950, 4),
        (500, 2200, 560, 255, 200, 145, 1000, 4),
        (1500, 2400, 560, 255, 200, 145, 1000, 4),
    ],
    "skyscraper_c3": [
        (-1237, 2043, 560, 255, 190, 130, 950, 4),
        (-1456, 2188, 560, 255, 190, 130, 950, 4),
        (-1016, 1982, 560, 255, 190, 130, 950, 4),
        (500, 2200, 560, 255, 200, 145, 1000, 4),
        (1500, 2400, 560, 255, 200, 145, 1000, 4),
    ],
    "metro_c1": [
        (-3100, 330, -560, 190, 215, 255, 800, 3),
        (-2683, 300, -560, 190, 215, 255, 800, 3),
        (-2500, 330, -560, 190, 215, 255, 800, 3),
        (-1346, -1310, -560, 190, 215, 255, 800, 3),
    ],
    "metro_c2": [
        (-3100, 330, -560, 190, 215, 255, 800, 3),
        (-2683, 300, -560, 190, 215, 255, 800, 3),
        (-2500, 330, -560, 190, 215, 255, 800, 3),
        (0, 0, -560, 190, 215, 255, 800, 3),
    ],
    "metro_c3": [
        (-3100, 330, -560, 190, 215, 255, 800, 3),
        (-2683, 300, -560, 190, 215, 255, 800, 3),
        (-2500, 330, -560, 190, 215, 255, 800, 3),
        (0, 0, -560, 190, 215, 255, 800, 3),
        # R88：出生点黑场补光（spawn -794,-2019,-736）
        (((-794, -2019, -640, 205, 225, 255, 950, 4))),
        (((-1150, -1800, -640, 205, 225, 255, 900, 3))),
        (((-450, -2250, -640, 205, 225, 255, 900, 3))),
        (((-1500, -2100, -640, 205, 225, 255, 900, 2))),
    ],
    "maze_alone": [
        (1552, 2100, 150, 255, 165, 95, 850, 4),
        (2432, -100, 150, 255, 165, 95, 850, 4),
        (2432, 2200, 150, 255, 165, 95, 900, 4),
        (800, 1000, 150, 255, 165, 95, 850, 4),
    ],
    "maze_c2": [
        (1552, 2100, 150, 255, 165, 95, 850, 4),
        (2432, -100, 150, 255, 165, 95, 850, 4),
        (800, 1000, 150, 255, 165, 95, 850, 4),
    ],
    "maze_c3": [
        (1552, 2100, 150, 255, 165, 95, 850, 4),
        (2432, -100, 150, 255, 165, 95, 850, 4),
        (800, 1000, 150, 255, 165, 95, 850, 4),
    ],
    "island_c1": [
        (0, 0, 900, 255, 225, 175, 1200, 3),
        (-1346, -1309, 420, 255, 225, 175, 1000, 3),
        (-1346, -900, 420, 255, 225, 175, 1000, 3),
        (-2200, 2200, 900, 255, 225, 175, 1200, 3),
    ],
    "island_c2": [
        (0, 0, 900, 255, 225, 175, 1200, 3),
        (-1346, -1309, 420, 255, 225, 175, 1000, 3),
        (-1346, -900, 420, 255, 225, 175, 1000, 3),
        (-2200, 2200, 900, 255, 225, 175, 1200, 3),
    ],
    "island_c3": [
        (0, 0, 900, 255, 225, 175, 1200, 3),
        (-1346, -1309, 420, 255, 225, 175, 1000, 3),
        (-1346, -900, 420, 255, 225, 175, 1000, 3),
        (-2200, 2200, 900, 255, 225, 175, 1200, 3),
    ],
    "wheat_c1": [
        (-7146, -7061, 700, 255, 206, 150, 1100, 5),
        (2000, 2600, 700, 255, 206, 150, 1100, 5),
        (-3181, 600, 760, 255, 206, 150, 1100, 5),
        (-5575, -1200, 760, 255, 206, 150, 1100, 5),
        (2872, 4300, 760, 255, 206, 150, 1100, 5),
    ],
    "wheat_c2": [
        (6200, 6200, 700, 255, 206, 150, 1100, 5),
        (5600, 5800, 760, 255, 206, 150, 1100, 5),
        (6800, 6600, 760, 255, 206, 150, 1100, 5),
    ],
    "wheat_c3": [
        (3000, 1000, 700, 255, 206, 150, 1100, 5),
        (2400, 1400, 760, 255, 206, 150, 1100, 5),
        (3600, 600, 760, 255, 206, 150, 1100, 5),
    ],
}


# 城市/海岛本身环境光较亮，动态灯只做点缀，避免把楼面洗白。
BRIGHT_SCALE = {
    "skyscraper_c1": 0.8,
    "skyscraper_c2": 0.8,
    "skyscraper_c3": 0.8,
    "island_c1": 0.5,
    "island_c2": 0.5,
    "island_c3": 0.5,
}


def entities_of(text: str):
    out = []
    depth = 0
    start = None
    for i, ch in enumerate(text):
        if ch == "{":
            depth += 1
            if depth == 1:
                start = i
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                out.append(text[start:i + 1])
                start = None
    return out


def add_lights(src: Path, dst: Path, lights):
    raw = bytearray(src.read_bytes())
    off, length, ver, four = struct.unpack_from("<iiii", raw, 12)
    text = bytes(raw[off:off + length]).decode("utf8", "ignore").rstrip("\x00")
    text = "\n".join(entities_of(text)) + "\n"
    for x, y, z, r, g, b, dist, bright in lights:
        text += f"""
{{
"classname" "light_dynamic"
"origin" "{x} {y} {z}"
"_light" "{r} {g} {b} 255"
"distance" "{dist}"
"brightness" "{bright}"
"lightworld" "1"
"style" "0"
}}
"""
    if off + length == len(raw):
        raw = raw[:off]
    new_off = len(raw)
    data = (text + "\x00").encode("utf8")
    raw.extend(data)
    struct.pack_into("<iiii", raw, 12, new_off, len(data), ver, four)
    dst.write_bytes(raw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("map")
    ap.add_argument("bsp")
    ap.add_argument("--out")
    ap.add_argument("--no-backup", action="store_true")
    args = ap.parse_args()
    src = Path(args.bsp)
    dst = Path(args.out) if args.out else src
    if args.no_backup and dst == src:
        pass
    elif dst == src:
        bak = src.with_suffix(src.suffix + ".bak-dynlight-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(src, bak)
        print("backup", bak.name)
    lights = LIGHTS[args.map]
    scale = BRIGHT_SCALE.get(args.map, 1.0)
    if scale != 1.0:
        lights = [(x, y, z, r, g, b, dist, bright * scale) for x, y, z, r, g, b, dist, bright in lights]
    add_lights(src, dst, lights)
    print("OK", dst, dst.stat().st_size, "lights", len(lights))


if __name__ == "__main__":
    main()


