import struct, pathlib, re
maps=['skyscraper_c1','skyscraper_c2','skyscraper_c3','metro_c1','metro_c2','metro_c3','maze_alone','island_c1','island_c2','island_c3','wheat_c1']
for m in maps:
 vmf=pathlib.Path('maps')/('maze_alone.vmf' if m=='maze_alone' else f'campaign/{m}.vmf')
 p=pathlib.Path('maps')/('maze_alone.bsp' if m=='maze_alone' else f'campaign/{m}.bsp')
 t=vmf.read_text(encoding='utf-8',errors='ignore')
 ent=re.findall(r'entity\s*\{[^{}]*\}',t,re.S)
 counts={}
 for e in ent:
  cn=re.search(r'"classname"\s+"([^"]*)"',e)
  if cn: counts[cn.group(1)]=counts.get(cn.group(1),0)+1
 d=p.read_bytes(); L=[struct.unpack_from('<iii4s',d,12+i*16) for i in range(64)]
 cub=L[42][1]; hdr=L[53][1]; wl=L[15][1]; wlh=L[54][1]
 print(f'{m:15s} cub={cub:8d} HDR={hdr:9d} WL={wl:6d} WLHDR={wlh:6d} dyn={counts.get("prop_dynamic",0)+counts.get("prop_dynamic_override",0):3d} static={counts.get("prop_static",0):3d} light={counts.get("light",0):3d} spot={counts.get("light_spot",0):3d} env={counts.get("light_environment",0):2d} fog={counts.get("env_fog_controller",0)} sun={counts.get("env_sun",0)} cubent={counts.get("env_cubemap",0)} sky={counts.get("env_sky",0)}')
