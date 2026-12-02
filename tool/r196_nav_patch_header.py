# R196：同步 nav_generate 重写后 BSP 与 NAV 头的 bsp_size
# NAV v16 头：magic(4) + version(2) + subversion(2) + reserved(4) + bsp_size(4)
import hashlib
import shutil
import struct
from pathlib import Path

root = Path(r'C:\Users\<user>\Documents\agent-workspace\default-workspace')
work = Path(r'D:\L4D2_Work\r196_navgen')
nav_src = work / 'nav_after_generate.nav'
bsp_new = work / 'bsp_after_generate.bsp'
nav_out = root / 'maps' / 'maze_route_shape.nav'
bsp_out = root / 'maps' / 'maze_route_shape.bsp'
game_maps = Path(r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps')

# 读入生成的 NAV，先校验 v16 头
data = bytearray(nav_src.read_bytes())
magic, version, subversion, reserved, old_bsp_size = struct.unpack_from('<IHHII', data, 0)
assert magic == 0xFEEDFACE, hex(magic)
assert version == 16 and subversion == 0, (version, subversion)

# nav_generate 会重写 BSP 并补 stringtable，因此头的 bsp_size 必须同步
new_bsp_size = bsp_new.stat().st_size
struct.pack_into('<I', data, 12, new_bsp_size)

nav_out.write_bytes(data)
shutil.copy2(bsp_new, bsp_out)
shutil.copy2(nav_out, game_maps / 'maze_route_shape.nav')
shutil.copy2(bsp_out, game_maps / 'maze_route_shape.bsp')

print('MAGIC_OK', hex(magic), 'VERSION', version, subversion)
print('BSP_SIZE_OLD', old_bsp_size)
print('BSP_SIZE_NEW', new_bsp_size)
print('NAV_BYTES', len(data))
print('NAV_SHA256', hashlib.sha256(data).hexdigest().upper())
print('BSP_BYTES', new_bsp_size)
print('BSP_SHA256', hashlib.sha256(bsp_out.read_bytes()).hexdigest().upper())
