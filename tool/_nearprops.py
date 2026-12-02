import re
p=r"maps\_beauty_probe_wheat8_20261124\wheat_beauty8_20261124.vmf"
t=open(p,encoding="utf-8",errors="ignore").read()
for blk in re.findall(r'entity\s*\{([\s\S]*?)\n\}',t):
    m=re.search(r'"model" "([^"]+)"',blk); o=re.search(r'"origin" "([^"]+)"',blk)
    if not m or not o: continue
    x,y,z=map(float,o.group(1).split())
    if abs(x-219)<450 and abs(y+500)<450:
        print(m.group(1).split('/')[-1], round(x),round(y),round(z))
