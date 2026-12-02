# R81 全材质替换：把 15 图里占比最高的旧材质，按主题换到统一的自定义材质库。
# 只改 brush side 的 material 字符串，不动几何与光照。
from __future__ import annotations

import re
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BACK = ROOT / "maps" / "r81_material_before"
BACK.mkdir(parents=True, exist_ok=True)

MAPS = {
    "city_c1": ROOT / "maps/campaign/skyscraper_c1.vmf",
    "city_c2": ROOT / "maps/campaign/skyscraper_c2.vmf",
    "city_c3": ROOT / "maps/campaign/skyscraper_c3.vmf",
    "metro_c1": ROOT / "maps/campaign/metro_c1.vmf",
    "metro_c2": ROOT / "maps/campaign/metro_c2.vmf",
    "metro_c3": ROOT / "maps/campaign/metro_c3.vmf",
    "maze_alone": ROOT / "maps/maze_alone.vmf",
    "maze_c2": ROOT / "maps/campaign/maze_c2.vmf",
    "maze_c3": ROOT / "maps/maze_c3.vmf",
    "island_c1": ROOT / "maps/campaign/island_c1.vmf",
    "island_c2": ROOT / "maps/campaign/island_c2.vmf",
    "island_c3": ROOT / "maps/campaign/island_c3.vmf",
    "wheat_c1": ROOT / "maps/campaign/wheat_c1.vmf",
    "wheat_c2": ROOT / "maps/campaign/wheat_c2.vmf",
    "wheat_c3": ROOT / "maps/campaign/wheat_c3.vmf",
}

ASPHALT = {f"concrete/blacktop_ext_0{i}": "coord2map/city_asphalt_plain" for i in range(1, 6)}

CITY = {
    **ASPHALT,
    "concrete/cinderwall02": "coord2map/city_wall_brick",
    "coord2map/facade_concrete": "coord2map/city_facade_concrete",
    "coord2map/facade_brick_night": "coord2map/city_facade_brick",
    "coord2map/facade_office_night": "coord2map/city_facade_office",
    "coord2map/facade_glass_night": "coord2map/city_glass",
    "glass/urban_glass_03": "coord2map/city_glass",
    "coord2map/window_lit": "coord2map/city_window_lit",
    "coord2map/window_glass": "coord2map/city_window_glass",
    "concrete/blend_sidewalk_01": "coord2map/city_sidewalk",
    "metal/metalwall003a": "coord2map/city_metal",
    "nature/dirt_ext_01": "coord2map/city_ground",
    "coord2map/roof": "coord2map/roof_dark",
    "concrete/roadcrosswalk_overlay": "coord2map/city_crosswalk",
    "coord2map/lane_mark": "coord2map/city_lane_mark",
    "coord2map/sidewalk_tile": "coord2map/city_sidewalk",
    "tile/urban_tilewall01a": "coord2map/city_facade_concrete",
}

METRO = {
    **ASPHALT,
    "concrete/cinderwall02": "coord2map/metro_wall_tile",
    "coord2map/facade_concrete": "coord2map/metro_facade",
    "concrete/blend_sidewalk_01": "coord2map/metro_floor",
    "concrete/concrete_floor_01": "coord2map/metro_floor",
    "metal/metalwall003a": "coord2map/city_metal",
    "metal/ceiling_white01": "coord2map/metro_ceiling",
    "glass/urban_glass_03": "coord2map/city_glass",
    "coord2map/window_lit": "coord2map/city_window_lit",
    "coord2map/window_glass": "coord2map/city_window_glass",
    "tile/urban_tilewall01a": "coord2map/metro_wall_tile",
    "plaster/plaster_ext_03": "coord2map/metro_plaster",
    "coord2map/roof": "coord2map/roof_dark",
}

MAZE = {
    **ASPHALT,
    "metal/metal_corrugated01a": "coord2map/maze_wall_metal",
    "dev/dev_hazzardstripe01a": "coord2map/maze_hazard",
    "metal/prodventa": "coord2map/maze_vent",
    "metal/metalwall074a": "coord2map/maze_wall_metal",
    "metal/quarrywall01b": "coord2map/maze_rock",
    "metal/metalfloor001a": "coord2map/maze_floor",
    "metal/ceiling_grey01": "coord2map/maze_ceiling",
    "metal/metalwall003a": "coord2map/maze_wall_metal",
    "concrete/cinderwall02": "coord2map/maze_concrete",
    "concrete/cinderwall03b": "coord2map/maze_concrete",
    "concrete/concretewall040a": "coord2map/maze_concrete",
    "concrete/concrete_floor_01": "coord2map/maze_floor",
    "metal/ceiling_white01": "coord2map/maze_ceiling",
    "tile/urban_tilewall01a": "coord2map/maze_concrete",
    "tile/yellow02": "coord2map/maze_hazard",
    "nature/ground_grass02": "coord2map/maze_concrete",
}

ISLAND = {
    **ASPHALT,
    "nature/dirt_ext_02": "coord2map/island_sand",
    "nature/ground_grass02": "coord2map/island_grass",
    "concrete/blend_sidewalk_01": "coord2map/island_concrete",
    "wood/wood_dock_pylon_01": "coord2map/island_wood",
    "concrete/cinderwall02": "coord2map/island_concrete",
    "concrete/concrete_ext_08": "coord2map/island_concrete",
    "metal/metal_corrugated03a": "coord2map/island_metal",
    "metal/metal_corrugated04a": "coord2map/island_metal",
    "plaster/plaster_ext_03": "coord2map/island_plaster",
    "concrete/roadcrosswalk_overlay": "coord2map/city_crosswalk",
    "coord2map/sidewalk_tile": "coord2map/island_concrete",
}

WHEAT = {
    **ASPHALT,
    "nature/dirt_ext_01": "coord2map/wheat_soil",
    "nature/roaddirt03": "coord2map/wheat_soil",
    "wheat/ground_drygrass": "coord2map/wheat_stubble",
    "nature/ground_grass02": "coord2map/wheat_grass",
    "coord2map/barn_white": "coord2map/barn_weathered",
    "buildings/composite001": "coord2map/barn_metal",
    "buildings/brick28b": "coord2map/wheat_brick",
    "wood/barn01": "coord2map/barn_wood",
    "concrete/cinderwall02": "coord2map/barn_weathered",
    "concrete/concrete_floor_01": "coord2map/wheat_soil",
    "coord2map/farm_road": "coord2map/wheat_road",
    "coord2map/farm_rut": "coord2map/wheat_rut",
    "coord2map/roof": "coord2map/wheat_roof",
}

THEME = {
    "city": CITY, "metro": METRO, "maze": MAZE, "island": ISLAND, "wheat": WHEAT,
}


def theme_of(name: str) -> str:
    for t in THEME:
        if name.startswith(t):
            return t
    return "city"


def main() -> None:
    total = 0
    for name, path in MAPS.items():
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        shutil.copy2(path, BACK / f"{name}_{stamp}.vmf")
        bsp = path.with_suffix(".bsp")
        if bsp.exists():
            shutil.copy2(bsp, BACK / f"{name}_{stamp}.bsp")
        text = path.read_text(errors="ignore")
        mapping = THEME[theme_of(name)]
        changed = 0
        for old, new in mapping.items():
            pat = re.compile(r'("material"\s*")' + re.escape(old) + r'(")')
            text, n = pat.subn(lambda m: m.group(1) + new + m.group(2), text)
            changed += n
        path.write_text(text)
        total += changed
        print(f"{name:10s} changed={changed:5d}")
    print(f"total material references changed={total}")


if __name__ == "__main__":
    main()
