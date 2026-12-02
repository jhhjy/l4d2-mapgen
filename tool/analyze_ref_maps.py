"""统计参考地图的 BSP 关卡信息：实体、几何规模、事件/道具密度。

只看设计，不导出任何参考地图资产。
"""
from collections import Counter
from pathlib import Path
import srctools.bsp as bsp

MAPS = [
    ("Poolcore pool1", r"C:\Users\<user>\Downloads\map_refs\poolcore\maps\pool1.bsp"),
    ("Poolcore pool2", r"C:\Users\<user>\Downloads\map_refs\poolcore\maps\pool2.bsp"),
    ("Poolcore pool3", r"C:\Users\<user>\Downloads\map_refs\poolcore\maps\pool3.bsp"),
    ("Poolcore pool4", r"C:\Users\<user>\Downloads\map_refs\poolcore\maps\pool4.bsp"),
    ("Poolcore pool5", r"C:\Users\<user>\Downloads\map_refs\poolcore\maps\pool5.bsp"),
    ("Minimalism m1", r"C:\Users\<user>\Downloads\map_refs\minimalist\maps\min_m1.bsp"),
    ("Minimalism m2", r"C:\Users\<user>\Downloads\map_refs\minimalist\maps\min_m2.bsp"),
    ("Minimalism m3", r"C:\Users\<user>\Downloads\map_refs\minimalist\maps\min_m3.bsp"),
    ("Minimalism m4", r"C:\Users\<user>\Downloads\map_refs\minimalist\maps\min_m4.bsp"),
    ("Our maze_ascent v25", r"maps\maze_ascent.bsp"),
]

INTEREST = [
    "info_player_start", "info_player_deathmatch", "info_player_terrorist",
    "trigger_changelevel", "trigger_once", "trigger_multiple", "trigger_hurt",
    "trigger_script", "trigger_weapon_strip", "trigger_finale", "trigger_finale_ignore",
    "logic_relay", "logic_timer", "logic_auto", "logic_branch", "logic_case",
    "func_button", "func_door", "func_breakable", "func_brush", "func_nav_blocker",
    "func_nav_avoid", "func_nav_prefer", "func_nav_connection",
    "prop_static", "prop_dynamic", "prop_physics", "prop_dynamic_override",
    "prop_physics_multiplayer", "physics_prop",
    "weapon_pistol", "weapon_smg", "weapon_rifle", "weapon_shotgun",
    "weapon_sniper", "weapon_grenadelauncher", "weapon_pipebomb",
    "weapon_molotov", "weapon_bile", "weapon_melee", "weapon_upgradepack_explosive",
    "weapon_upgradepack_incendiary", "weapon_first_aid_kit", "weapon_pain_pills",
    "weapon_adrenaline", "weapon_defibrillator",
    "item_healthkit", "item_pain_pills", "item_adrenaline", "item_defibrillator",
    "upgrade_item", "upgrade_laser_sight",
    "env_fade", "game_text", "point_viewcontrol", "scripted_sequence",
    "ambient_generic", "env_soundscape", "env_soundscape_proxy", "env_soundscape_triggerable",
    "env_entity_maker", "point_template", "env_spawner", "info_director",
    "info_gamemode", "info_remarkable", "point_commentary_node",
    "env_fire", "env_steam", "env_smokestack", "env_sprite", "env_sun",
    "light", "light_spot", "light_environment", "env_fog_controller",
    "func_instance_io_proxy", "logic_measure_movement", "logic_collision_pair",
]

EVENT_KEYS = [
    "trigger_once", "trigger_multiple", "logic_relay", "logic_timer",
    "func_button", "func_door", "func_breakable", "env_entity_maker",
    "point_template", "scripted_sequence", "point_viewcontrol", "env_fade",
    "game_text", "ambient_generic",
]


def bbox_of(m):
    if not m.vertexes:
        return None
    xs = [v.x for v in m.vertexes]
    ys = [v.y for v in m.vertexes]
    zs = [v.z for v in m.vertexes]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


for label, path in MAPS:
    p = Path(path)
    if not p.exists():
        print(f"!! missing {label}: {path}")
        continue
    m = bsp.BSP(path)
    ents = list(m.ents.entities)
    counts = Counter(str(e["classname"]) for e in ents)
    bb = bbox_of(m)
    print("=" * 78)
    print(f"{label}  bytes={p.stat().st_size:,}  faces={len(m.faces):,}  brushes={len(m.brushes):,}  ents={len(ents):,}")
    if bb:
        print(f"  bbox x={bb[0]:.0f}..{bb[3]:.0f} y={bb[1]:.0f}..{bb[4]:.0f} z={bb[2]:.0f}..{bb[5]:.0f}"
              f"  size=({bb[3]-bb[0]:.0f},{bb[4]-bb[1]:.0f},{bb[5]-bb[2]:.0f})")
    print("  gameplay:")
    for cls in INTEREST:
        c = counts.get(cls, 0)
        if c:
            print(f"    {cls:32s} {c}")
    print("  top classes:")
    for cls, c in counts.most_common(18):
        print(f"    {cls:36s} {c}")
    starts = [e for e in ents if str(e["classname"]) == "info_player_start"]
    if starts:
        print("  starts:", [str(e["origin"]) for e in starts[:6]])
    changes = [e for e in ents if str(e["classname"]) == "trigger_changelevel"]
    if changes:
        print("  changelevels:", [(e["map"], e["targetname"]) for e in changes[:6]])
