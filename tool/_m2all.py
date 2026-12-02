import re
p=open('maps/campaign/metro_c2.vmf',encoding='utf-8',errors='ignore').read()
for b in re.findall(r'entity\s*\{[^{}]*\}',p,re.S):
    cn=re.search(r'"classname"\s+"([^"]*)"',b)
    t=re.search(r'"targetname"\s+"([^"]*)"',b)
    o=re.search(r'"origin"\s+"([^"]*)"',b)
    m=re.search(r'"model"\s+"([^"]*)"',b)
    if cn and 'prop_' in cn.group(1) and o:
        print(f'{cn.group(1):24s} {t.group(1) if t else "-":24s} {o.group(1):28s} {m.group(1) if m else ""}')
