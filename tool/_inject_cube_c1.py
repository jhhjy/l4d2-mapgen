import sys, struct, pathlib, hashlib
sys.path.insert(0,r'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool')
import install_all_details as I
p=pathlib.Path(r'maps\_quality_probe_skyscraper_c1_20261124\skyscraper_c1.bsp')
data=p.read_bytes(); header,lumps=I.parse_lumps(data)
ent=data[lumps[0][0]:lumps[0][0]+lumps[0][1]].decode('latin-1').rstrip('\x00')
next_id=I.max_id(ent)+1
blocks=[]
for i,(x,y,z) in enumerate([(-1650,-1650,650),(-2010,-2000,662)],1):
 b=("{\n"
    f'\t"id" "{next_id}"\n'
    '\t"classname" "env_cubemap"\n'
    '\t"cubemapsize" "128"\n'
    f'\t"origin" "{x} {y} {z}"\n'
    f'\t"targetname" "quality_cubemap_c1_{i}"\n'
    "}\n")
 next_id+=1; blocks.append(b)
new_ent=(ent.rstrip()+"\n"+"".join(blocks)+"\x00").encode('latin-1')
new,meta=I.rebuild_bsp(data,new_ent)
p.write_bytes(new)
print('injected',len(blocks),'ENT',lumps[0][1],'->',len(new_ent),'BSP',len(data),'->',len(new))
