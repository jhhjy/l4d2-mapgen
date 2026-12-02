# 临时脚本：从游戏 VPK 列出可用于下一批细节的模型名。
from srctools.filesys import get_filesystem

GAME = r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk'
fs = get_filesystem(GAME)
folders = [
    'models/props_trainstation', 'models/props_street', 'models/props_farm',
    'models/props_interiors', 'models/props_junk', 'models/props_urban',
    'models/props_foliage', 'models/props_c17',
]
keywords = (
    'clock', 'ticket', 'bench', 'newspaper', 'newsstand', 'mail', 'cart', 'wheel',
    'barrel', 'crate', 'table', 'chair', 'sofa', 'cooler', 'icechest', 'sleeping',
    'tools', 'bucket', 'trash', 'planter', 'pot', 'lamp', 'light', 'shelf', 'locker',
    'counter', 'fridge', 'washer', 'dryer', 'pump', 'hose', 'sign', 'stand', 'dispenser',
    'vending', 'atm', 'phone', 'tractor', 'hay', 'tire', 'pallet', 'propane', 'gas',
    'can', 'box', 'bag', 'luggage', 'suitcase', 'table', 'stool',
)
seen = set()
for folder in folders:
    for entry in fs.walk_folder(folder):
        path = str(entry.path)
        if not path.endswith('.mdl'):
            continue
        name = path.rsplit('/', 1)[-1].lower()
        if any(k in name for k in keywords):
            if path not in seen:
                seen.add(path)
                print(path)
