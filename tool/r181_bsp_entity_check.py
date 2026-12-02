# 检查 BSP 实体：出生点、worldspawn、道具数量与图标，排查无窗口启动崩溃。
import re
import struct
from pathlib import Path

for name in ("maze_alone", "maze_route_clean2", "maze_route_test", "maze_route_v_nomvc"):
    p = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps") / f"{name}.bsp"
    if not p.exists():
        continue
    data = p.read_bytes()
    version = struct.unpack_from("<i", data, 0)[0]
    off, length = struct.unpack_from("<ii", data, 12)
    text = data[off:off + length].decode("utf-8", "ignore").replace("\0", "")
    ents = text.split("{")
    spawn = []
    world = []
    props = 0
    for b in ents:
        if '"classname" "info_player_start"' in b:
            origin = re.search(r'"origin" "([^"]+)"', b)
            spawn.append(origin.group(1) if origin else "?")
        if '"classname" "worldspawn"' in b:
            world.append(b.strip()[:200])
        if '"classname" "prop_physics"' in b:
            props += 1
    print(name, "version", version, "bsp", len(data), "entity_lump", length,
          "spawn", spawn, "props", props, "world", bool(world))
