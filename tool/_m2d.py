import re
p=open('maps/campaign/metro_c2.vmf',encoding='utf-8',errors='ignore').read()
for b in re.findall(r'entity\s*\{[^{}]*\}',p,re.S):
    t=re.search(r'"targetname"\s+"([^"]*)"',b)
    o=re.search(r'"origin"\s+"([^"]*)"',b)
    m=re.search(r'"model"\s+"([^"]*)"',b)
    if t and '_detail_' in t.group(1):
        print(t.group(1), o.group(1) if o else '?', m.group(1) if m else '?')
