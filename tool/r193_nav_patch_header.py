# R193：把 NAV 头里的 BSP 文件尺寸改为 nav_generate 重写后的新 BSP 尺寸
# L4D2 NAV v16 头：magic(4) + version(2) + subversion(2) + 保留(4) + bsp_size(4)
# 注：如果直接恢复旧 BSP，游戏会认为 NAV 过期并提示 stringtable 缺失；这里采用新 BSP + 同步尺寸
import struct
import shutil
from pathlib import Path

root = Path(r'C:\Users\<user>\Documents\agent-workspace\default-workspace')
nav_src = Path(r'D:\L4D2_Work\r193_nav_generated\maze_route_shape.nav')
bsp_new = Path(r'D:\L4D2_Work\r193_nav_generated\maze_route_shape.navgen.bsp')
nav_out = root / 'maps' / 'maze_route_shape.nav'
bsp_out = root / 'maps' / 'maze_route_shape.bsp'

# 读入生成的 NAV，校验 magic / version
data = bytearray(nav_src.read_bytes())
magic, version, subversion, reserved, old_bsp_size = struct.unpack_from('<IHHII', data, 0)
assert magic == 0xFEEDFACE, hex(magic)
assert version == 16 and subversion == 0, (version, subversion)
new_bsp_size = bsp_new.stat().st_size

# 只改 bsp_size 字段；其余导航区域数据保持原样
struct.pack_into('<I', data, 12, new_bsp_size)
nav_out.write_bytes(data)
shutil.copy2(bsp_new, bsp_out)
shutil.copy2(nav_out, r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\maze_route_shape.nav')
shutil.copy2(bsp_out, r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\maze_route_shape.bsp')

print('MAGIC_OK', hex(magic), 'VER', version, subversion)
print('BSP_SIZE_OLD', old_bsp_size)
print('BSP_SIZE_NEW', new_bsp_size)
print('NAV_BYTES', len(data))
print('NAV_SHA256', __import__('hashlib').sha256(data).hexdigest().upper())
print('BSP_SHA256', __import__('hashlib').sha256(bsp_out.read_bytes()).hexdigest().upper())
