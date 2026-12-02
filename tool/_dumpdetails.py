import re, pathlib, json
maps=['skyscraper_c1','skyscraper_c2','skyscraper_c3','metro_c1','metro_c2','metro_c3','maze_alone','island_c1','island_c2','island_c3','wheat_c1']
for m in maps:
    p=pathlib.Path('maps')/('maze_alone.vmf' if m=='maze_alone' else 'campaign')/(m+'.vmf')
    if not p.exists(): print('MISS',p); continue
    t=p.read_text(encoding='utf-8',errors='ignore')
    ents=[]
    for b in re.findall(r'entity\s*\{[^{}]*\}',t):
        if '_detail_' not in b: continue
        d=dict(re.findall(r'"([^"]+)"\s+"([^"]*)"',b))
        try: o=[float(x) for x in d.get('origin','').split()[:3]]
        except: continue
        ents.append((d.get('targetname'),d.get('model','').split('/')[-1],o,d.get('angles')))
    print('\n##',m,len(ents))
    for e in ents: print(f"{e[0]:26s} {e[1]:30s} {e[2]} ang={e[3]}")
