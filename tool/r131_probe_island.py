# -*- coding: utf-8 -*-
"""R131 探针：island_c1 出生点、附近实体、候选海滩道具模型尺寸。"""
import re
import struct
from pathlib import Path

from srctools.filesys import VPKFileSystem
from srctools.mdl import Model

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c1.bsp"
FS = VPKFileSystem(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk")
MODELS = [
    "models/props_urban/life_ring001.mdl",
    "models/props_urban/buoy001.mdl",
    "models/props_urban/buoy002.mdl",
    "models/props_equipment/cooler.mdl",
    "models/props_unique/airport/luggage1.mdl",
    "models/props_unique/airport/luggage2.mdl",
    "models/props_junk/wood_pallet001a.mdl",
    "models/props_de_inferno/hay_bail_stack.mdl",
    "models/props_urban/round_table_umbrella001.mdl",
]


def entities():
    """读取 BSP 实体字典列表。"""
    raw = BSP.read_bytes()
    off, length = struct.unpack_from("<ii", raw, 12)
    text = raw[off:off + length].decode("utf-8", "replace")
    return [{m[0]: m[1] for m in re.findall(r'"([^"]+)"\s+"([^"]*)"', b)} for b in re.findall(r"\{[^{}]*\}", text)]


def main():
    rows = entities()
    print("size", BSP.stat().st_size)
    for r in rows:
        cn = r.get("classname", "")
        if cn in ("info_player_start", "info_player_start_aw", "trigger_once", "env_fog_controller", "env_sun", "shadow_control") or cn.startswith("weapon_"):
            print("ENT", cn, "|", r.get("targetname", ""), "|", r.get("origin", ""), "|", r.get("angles", ""))
    print("--- models ---")
    for p in MODELS:
        try:
            m = Model(FS, FS[p])
            mn, mx = m.hull_min, m.hull_max
            print(f"{p}|min=({mn.x:.2f},{mn.y:.2f},{mn.z:.2f})|max=({mx.x:.2f},{mx.y:.2f},{mx.z:.2f})|dims=({mx.x-mn.x:.2f},{mx.y-mn.y:.2f},{mx.z-mn.z:.2f})")
        except Exception as e:
            print("ERR", p, e)


if __name__ == "__main__":
    main()
