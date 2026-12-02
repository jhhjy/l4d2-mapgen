# 校验 11 张定稿图的工作区 BSP 与游戏 BSP 是否逐字节一致。
# 只读文件并写 reports/map_copy_verify_20261122.json，不改地图。
import datetime
import hashlib
import json
import os

WS = r'C:\Users\<user>\Documents\agent-workspace\default-workspace'
GAME_MAPS = r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps'
MAPS = [
    ('skyscraper_c1', 'maps/campaign'), ('skyscraper_c2', 'maps/campaign'), ('skyscraper_c3', 'maps/campaign'),
    ('metro_c1', 'maps/campaign'), ('metro_c2', 'maps/campaign'), ('metro_c3', 'maps/campaign'),
    ('maze_alone', 'maps'), ('island_c1', 'maps/campaign'), ('island_c2', 'maps/campaign'),
    ('island_c3', 'maps/campaign'), ('wheat_c1', 'maps/campaign'),
]


def sha1(path):
    h = hashlib.sha1()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest().upper()


rows = []
for name, sub in MAPS:
    work = os.path.join(WS, sub, name + '.bsp')
    game = os.path.join(GAME_MAPS, name + '.bsp')
    work_hash = sha1(work)
    game_hash = sha1(game)
    rows.append({
        'map': name,
        'work_bsp': os.path.getsize(work),
        'game_bsp': os.path.getsize(game),
        'sha1': work_hash,
        'game_sha1': game_hash,
        'same': work_hash == game_hash,
    })

work_nav = os.path.join(WS, 'maps/campaign/wheat_c1.nav')
game_nav = os.path.join(GAME_MAPS, 'wheat_c1.nav')
nav = {
    'work': os.path.getsize(work_nav),
    'game': os.path.getsize(game_nav),
    'same': sha1(work_nav) == sha1(game_nav),
}

doc = {
    'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
    'maps': rows,
    'wheat_nav': nav,
}
out = os.path.join(WS, 'reports', 'map_copy_verify_20261122.json')
with open(out, 'w', encoding='utf-8') as f:
    json.dump(doc, f, ensure_ascii=False, indent=2)
print('WROTE', out)
print('MISMATCH', sum(1 for r in rows if not r['same']))
for r in rows:
    print(r['map'], r['same'], r['sha1'])
