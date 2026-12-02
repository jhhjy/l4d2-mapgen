import hashlib, pathlib, json
root=pathlib.Path('.')
game=pathlib.Path(r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps')
maps=['skyscraper_c1','skyscraper_c2','skyscraper_c3','metro_c1','metro_c2','metro_c3','maze_alone','island_c1','island_c2','island_c3','wheat_c1']
def h(p): return hashlib.sha1(p.read_bytes()).hexdigest()
for m in maps:
    src=root/'maps'/('maze_alone.bsp' if m=='maze_alone' else f'campaign/{m}.bsp')
    dst=game/f'{m}.bsp'
    print(m, 'OK' if h(src)==h(dst) else 'MISMATCH', dst.stat().st_size)
