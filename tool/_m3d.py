import re
p=open('maps/campaign/metro_c3.vmf',encoding='utf-8',errors='ignore').read()
for b in re.findall(r'entity\s*\{[^{}]*\}',p,re.S):
    t=re.search(r'"targetname"\s+"([^"]*)"',b); o=re.search(r'"origin"\s+"([^"]*)"',b); m=re.search(r'"model"\s+"([^"]*)"',b)
    if t and '_detail_' in t.group(1): print(f'{t.group(1):22s} {o.group(1) if o else "?":26s} {m.group(1) if m else ""}')
