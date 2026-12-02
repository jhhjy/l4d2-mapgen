# R199：同步 maze_alone 的 NAV 头 bsp_size，并把 nav_generate 写过的 BSP 取回工作区
# NAV v16 头：magic(4) + version(2) + subversion(2) + reserved(4) + bsp_size(4)
import hashlib
import shutil
import struct
from pathlib import Path

root = Path(r'C:\Users\<user>\Documents\agent-workspace\default-workspace')
game_maps = Path(r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps')
bsp_src = game_maps / 'maze_alone.bsp'
nav_src = game_maps / 'maze_alone.nav'
nav_out = root / 'maps' / 'maze_alone.nav'
bsp_out = root / 'maps' / 'maze_alone.bsp'

# 读取引擎刚写出的 NAV，校验 v16 头
data = bytearray(nav_src.read_bytes())
magic, version, subversion, reserved, old_bsp_size = struct.unpack_from('<IHHII', data, 0)
assert magic == 0xFEEDFACE, hex(magic)
assert version == 16 and subversion == 0, (version, subversion)

# nav_generate 补写 stringtable 后 BSP 会变大，NAV 头的 bsp_size 必须同步
new_bsp_size = bsp_src.stat().st_size
struct.pack_into('<I', data, 12, new_bsp_size)

nav_out.write_bytes(data)
shutil.copy2(bsp_src, bsp_out)
shutil.copy2(bsp_out, game_maps / 'maze_alone.bsp')
shutil.copy2(nav_out, game_maps / 'maze_alone.nav')

print('MAGIC_OK', hex(magic), 'VERSION', version, subversion)
print('BSP_SIZE_OLD', old_bsp_size)
print('BSP_SIZE_NEW', new_bsp_size)
print('NAV_BYTES', len(data))
print('NAV_SHA256', hashlib.sha256(data).hexdigest().upper())
print('BSP_BYTES', new_bsp_size)
print('BSP_SHA256', hashlib.sha256(bsp_out.read_bytes()).hexdigest().upper())
