import re, pathlib
maps=['skyscraper_c1','skyscraper_c2','skyscraper_c3','metro_c1','metro_c2','metro_c3','maze_alone','island_c1','island_c2','island_c3']
for m in maps:
 p=pathlib.Path('maps')/('maze_alone.vmf' if m=='maze_alone' else f'campaign/{m}.vmf')
 if not p.exists(): continue
 t=p.read_text(encoding='utf-8',errors='ignore')
 print('\n'+m)
 for b in re.findall(r'entity\s*\{[^{}]*\}',t,re.S):
  cn=re.search(r'"classname"\s+"([^"]*)"',b); o=re.search(r'"origin"\s+"([^"]*)"',b)
  if cn and ('player' in cn.group(1) or 'info_' in cn.group(1)):
   print(' ',cn.group(1), o.group(1) if o else '?')
