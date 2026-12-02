# 合并第三十六批安装记录：island_c3 采用第二次安装（避开路灯杆）的记录。
import json
from pathlib import Path

root = Path(r'C:\Users\<user>\Documents\agent-workspace\default-workspace')
base = root / 'reports' / 'all_maps_detail_round36_install_20261123.json'
i3v2 = root / 'reports' / 'all_maps_detail_round36_install_i3v2_20261123.json'
rows = json.loads(base.read_text(encoding='utf-8'))
new_i3 = json.loads(i3v2.read_text(encoding='utf-8'))[0]
# 保留前三图，替换 island_c3 为最终落点。
rows = [r for r in rows if r['map'] != 'island_c3'] + [new_i3]
base.with_suffix('.json.before-i3move').write_text(base.read_text(encoding='utf-8'), encoding='utf-8')
base.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('rows', [(r['map'], r['added'], r['bsp_after']) for r in rows])
