# 核查首图里的门实体：是否真的放了 prop_door_rotating，位置在哪
import re
p = r'D:\L4D2_Work\_r517\rp5_takeover\r530_first_min.vmf'
text = open(p, 'r', encoding='utf-8', errors='replace').read()
blocks = re.findall(r'(?s)entity\r?\n\{(.*?)\r?\n\}', text)
found = []
for b in blocks:
    m = re.search(r'"classname"\s+"([^"]+)"', b)
    if not m: continue
    cls = m.group(1)
    if 'door' in cls:
        o = re.search(r'"origin"\s+"([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)"', b)
        a = re.search(r'"angles"\s+"([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)"', b)
        md = re.search(r'"model"\s+"([^"]+)"', b)
        found.append((cls, o.group(0) if o else '无 origin', a.group(0) if a else '', md.group(1) if md else ''))
print('门类实体共', len(found), '个')
for f in found[:12]: print('  ', f)
